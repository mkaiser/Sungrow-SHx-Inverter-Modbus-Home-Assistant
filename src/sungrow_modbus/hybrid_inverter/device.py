"""The top-level Sungrow inverter object.

Consumers construct one of these from a ``ModbusUnit`` and then read plain
Python attributes; nothing here knows about Home Assistant.
"""

from __future__ import annotations

from datetime import UTC
import logging
import time
from typing import TypeGuard

from modbus_connection import (
    ModbusConnectionError,
    ModbusError,
    ModbusTimeoutError,
    ModbusUnit,
)
from modbus_connection.model import Component

from ..addresses import Address, field_address, read
from ..clock import SystemClock
from ..const import model_for
from ..device import RefusalMemory, async_link_back
from ..identity import InverterIdentity
from ..model import RegisterValue, UpdateReport, present
from .capabilities import (
    Capability,
    Family,
    absent_on_firmware,
    family_for,
    probe,
    resolve,
)
from .components import InverterControl
from .derived import Derived
from .grid_day import GRID_COUNTERS, GridDay
from .registers import ALL_ONES_ON_K, COMPONENTS, TIER_COMPONENTS

_LOGGER = logging.getLogger(__name__)

#: The components a capability's absence takes off the wire, for the
#: capabilities `capabilities.ABSENT_ON_FIRMWARE` can rule out. Only those:
#: the family table decides which entities exist and leaves the polling alone,
#: because a family entry is a remark and a probe outranks it. A firmware
#: entry is a measurement of a register that hangs up the link, and not
#: reading it is the whole fix.
FIRMWARE_GATED_COMPONENTS: dict[Capability, tuple[str, ...]] = {
    Capability.FIRMWARE_VERSIONS: (
        "firmware_block_inverter",
        "firmware_block_communication_module",
        "firmware_block_battery",
    ),
    Capability.METER_CHANNEL_2: ("meter_channel_2",),
    # The backup output's registers share the read, so a firmware is entered
    # with this only where it answers neither.
    Capability.METER_PHASE_MEASUREMENTS: ("backup_and_meter_phases",),
}


def skipped_on_firmware(strings: tuple[str | None, str | None]) -> frozenset[str]:
    """Components the firmware of these two strings is measured not to answer."""
    return frozenset(
        name
        for capability in absent_on_firmware(strings)
        for name in FIRMWARE_GATED_COMPONENTS.get(capability, ())
    )


#: What `async_update_firmware` reads, in order: the component carrying 2582,
#: then the one carrying 13250, which 2582 may rule out.
FIRMWARE_COMPONENTS: tuple[str, ...] = ("slowest_input", "firmware_block_inverter")


def _no_answer(err: ModbusError | None) -> TypeGuard[ModbusError]:
    """Whether a read got no answer at all: a timeout or a lost connection."""
    return isinstance(err, (ModbusConnectionError, ModbusTimeoutError))


#: Register 5017, the PV input power.
PV_POWER = "total_dc_power"

#: The fields `SungrowInverter.shown` has a stand-in for.
STOOD_IN_FOR: frozenset[str] = frozenset({*GRID_COUNTERS, PV_POWER})


class SungrowInverter(RefusalMemory):
    """A Sungrow inverter on one Modbus unit.

    The register map is split across components by poll interval, so a caller
    refreshes a tier at a time rather than the whole map at once — which is
    what lets a 5-second reading stay 5 seconds old without dragging the
    slow-moving totals along with it.
    """

    def __init__(self, unit: ModbusUnit) -> None:
        """Bind every component to a unit handle."""
        self._unit = unit
        self._init_refusals()
        self.identity = InverterIdentity(unit)
        # Write-only, and not in COMPONENTS, so no coordinator ever polls it.
        self.control = InverterControl(unit)
        for attribute, component in COMPONENTS.items():
            setattr(self, attribute, component(unit))
        self.clock: SystemClock
        self.derived = Derived(self)
        #: The day's import and export, where 13036 and 13045 fall behind.
        self.grid_day = GridDay()
        #: The controls this device's own capability test watched work
        #: (`capability_test.unlock`), set by whoever keeps its runs.
        self.confirmed_here: frozenset[Capability] = frozenset()
        #: The trackers this device has shown carrying a string
        #: (`capabilities.KEPT_ONCE_SEEN`), set by whoever keeps the entry, so
        #: a night's zeros do not read as absence.
        self.seen: frozenset[Capability] = frozenset()
        # Field names are unique across components, which the tests assert, so
        # a derived value can ask for one without knowing where it lives.
        self._fields = {
            name: attribute
            for attribute, component in COMPONENTS.items()
            for name in vars(component)
            if not name.startswith("_")
            and name not in {"register_space", "declared_fields"}
        }

    def component(self, attribute: str) -> Component:
        """Return one component by the name entity descriptions refer to it by."""
        return getattr(self, attribute)  # type: ignore[no-any-return]

    @property
    def field_names(self) -> frozenset[str]:
        """Every field name this device can be asked for, by `field()`.

        Public because callers outside the library need to enumerate what a
        device offers -- the diagnosis publishes one value per field, and the
        diagnostics download does the same. Reading `_fields` instead would be
        worse here than it usually is: this library is pinned by version in
        the integration's manifest, so renaming a private attribute would ship
        as a perfectly good release and break the integration at runtime.
        """
        return frozenset(self._fields)

    def field(self, name: str) -> RegisterValue:
        """Return one register's value by name, wherever it lives.

        None for a field an SH5K answers with all ones (`ALL_ONES_ON_K`).
        """
        attribute = self._fields.get(name)
        if attribute is None:
            raise AttributeError(f"no register named {name!r}")
        value = present(getattr(self.component(attribute), name))
        if (
            value is not None
            and value == ALL_ONES_ON_K.get(name)
            and family_for(self.device_type_code) is Family.K
        ):
            return None
        return value

    def shown(self, name: str) -> RegisterValue:
        """Return `field(name)`, or what stands in where that register does not report.

        Each of `STOOD_IN_FOR`: the day's energy where a daily counter falls
        behind, the tracker sum where the PV power reads 0 beside trackers
        carrying current (`Derived.pv_power`). For whatever shows or computes
        with one of them. What judges the registers themselves -- the
        diagnosis, its plausibility checks -- reads `field`.
        """
        if name == PV_POWER:
            return self.derived.pv_power
        value = self.grid_day.value(name)
        return self.field(name) if value is None else value

    def _note_counters(self, updated: set[str]) -> None:
        """Feed `grid_day` with the clock and the counters a poll just read."""
        # Not read, or no time of day: the last offset stands.
        if "clock" in updated and (reading := self.clock.reading) is not None:
            clock, at = reading
            self.grid_day.note_clock(at, clock.replace(tzinfo=UTC))
        if "energy_input" in updated:
            self.grid_day.update(time.time(), self.field)

    @property
    def serial_number(self) -> str | None:
        """Serial number, or None until the identity has been read."""
        return self.identity.serial_number or None

    @property
    def device_type_code(self) -> int | None:
        """Raw model code, or None until the identity has been read."""
        return self.identity.device_type_code

    @property
    def model(self) -> str | None:
        """Model name, or None if the code is unknown to this library."""
        return model_for(self.device_type_code)

    @property
    def firmware(self) -> str | None:
        """The ARM firmware version (register 2582), or None until it is read.

        One of the two strings the firmware tables are keyed by, and what
        changes when the inverter is updated -- `sungrow_version_1` reads
        `SAPPHIRE-H_01011.95.14`, where the hardware strings beside it do not
        move. `async_update_firmware` reads it before the first poll, so a
        gate keyed on it never costs a round of the reads it exists to skip.
        """
        return self._text("sungrow_version_1")

    @property
    def inverter_firmware(self) -> str | None:
        """The inverter firmware string (register 13250), or None.

        `SAPPHIRE-H_B001.V000.P023`: the other string the firmware tables are
        keyed by, and the one that decides register 31211 -- two inverters on
        95.12 differ there, and their 13250 strings say why. None where it
        has not been read, where it answered empty, and on firmware that
        hangs up on it, which is never asked.
        """
        return self._text("inverter_firmware_version")

    @property
    def firmware_strings(self) -> tuple[str | None, str | None]:
        """Both firmware strings, as the capability tables match them."""
        return (self.firmware, self.inverter_firmware)

    def _text(self, name: str) -> str | None:
        """Return a string field trimmed, or None where it says nothing."""
        value = self._read_or_none(name)
        return value.strip() if isinstance(value, str) and value.strip() else None

    def skipped_components(self) -> frozenset[str]:
        """Components this firmware is measured not to answer, so never read."""
        return skipped_on_firmware(self.firmware_strings)

    @property
    def output_type(self) -> int | None:
        """What register 5002 says about phases, which beats inferring it."""
        return self.identity.output_type

    def capabilities(
        self, probed: frozenset[Capability] | None = None
    ) -> frozenset[Capability]:
        """Return what this device has, from what it said and what answered.

        With no probe supplied it takes one from the registers already read,
        so this is only meaningful after a poll — before that every optional
        block looks absent, which is why setup reads before it asks.
        """
        if probed is None:
            probed = probe(self._read_or_none, self.seen)
        return resolve(
            self.output_type, probed, self.firmware_strings, self.confirmed_here
        )

    def probed_capabilities(self) -> frozenset[Capability]:
        """Return the capabilities whose registers actually answered.

        The raw probe, before `resolve` adds what the entry kept and what
        the firmware removes. `capabilities()` is what callers normally want; this
        is for the diagnostics download, which reports the two side by side so
        that a table disagreeing with the hardware is visible rather than
        silently overruled.
        """
        return probe(self._read_or_none)

    def _read_or_none(self, name: str) -> object:
        """Return a register's value, or None if this device has no such field."""
        try:
            return self.field(name)
        except AttributeError:
            return None

    async def async_read_words(self, space: str, address: int, count: int) -> list[int]:
        """Read raw words at one address, for a diagnosis probe.

        The seam a capability diagnosis needs and the components cannot give it:
        `document_probes.PROBES` asks about addresses chosen to answer a
        *question* -- is there a third tracker, does this path forward the
        6100 block -- and several of them are not in any component this
        library maps. Raises, because only the caller can tell a refusal from
        a timeout and the difference is the whole point of asking.
        """
        if space == "holding":
            return list(await self._unit.read_holding_registers(address, count))
        return list(await self._unit.read_input_registers(address, count))

    async def async_read(self, where: Address) -> list[int]:
        """Read one named block -- see `addresses`. Raises, like `async_read_words`."""
        return await read(self._unit, where)

    async def async_write_word(self, address: int, word: int) -> None:
        """Write one raw holding word, bypassing every field's scale.

        The capability test's restore needs it: putting back the word a register
        held is the one write whose correctness does not depend on the scale
        under test. Raises, like `async_read_words`.
        """
        await self._unit.write_register(address, word)

    async def async_write_block(self, address: int, words: list[int]) -> None:
        """Write raw holding words with function 0x10, even a single one.

        The capability test asks whether a register that refuses 0x06 takes
        0x10 (33209 on the SH-T). An SH10RT on P020 refuses a block word by
        word: the words before the refused one are stored. Raises, like
        `async_read_words`.
        """
        await self._unit.write_registers(address, list(words))

    async def async_update_identity(self) -> None:
        """Read the identity block. Raises on failure; the caller decides."""
        await self.identity.async_update()

    async def async_update_firmware(self) -> UpdateReport:
        """Read both firmware strings, before anything decides on them.

        Firmware first, then everything it gates: what is read, and what the
        device is judged to have. 2582 arrives with `slowest_input`, and 13250
        is asked only once 2582 is known, because one measured firmware closes
        the connection on it. A block that refuses is a None like any other;
        a lost link raises, as a poll does.
        """
        return await self._async_update_components(FIRMWARE_COMPONENTS)

    async def async_update_tier(self, tier: str) -> UpdateReport:
        """Poll every component belonging to one tier.

        Named rather than keyed by interval, because the interval is a
        setting: slowing the fast tier to 60 seconds must not merge it with
        the medium one.
        """
        return await self._async_update_components(TIER_COMPONENTS[tier])

    async def async_update(self) -> UpdateReport:
        """Read identity and every tier, as a config flow probe does."""
        await self.async_update_identity()
        report = UpdateReport()
        for tier in TIER_COMPONENTS:
            report = report | await self.async_update_tier(tier)
        return report

    async def _async_attempt(self, name: str) -> ModbusError | None:
        """Read one component, once more if the connection was lost.

        Return what it failed with, or None once it answered.
        """
        try:
            try:
                await self.component(name).async_update()
            except ModbusConnectionError as err:
                _LOGGER.debug("%s lost the connection, retrying: %s", name, err)
                await self.component(name).async_update()
        except ModbusError as err:
            return err
        return None

    async def _async_require_link(self, err: ModbusError) -> None:
        """Return once the inverter answers after `err`; raise if it does not."""
        if await self.async_link_back():
            return
        if isinstance(err, ModbusConnectionError):
            raise err
        raise ModbusConnectionError(str(err)) from err

    async def async_link_back(self) -> bool:
        """Wait until the inverter answers again after a block that got nothing.

        A Modbus proxy repeats an unanswered question itself and holds the link
        for about 20 s, twice its timeout, then closes the session. The next
        block asked in that time is lost although the inverter would answer it
        (#813), so ask for one word it always has until it comes. Without a
        proxy the first ask is answered at once. `Prober` waits the same way,
        and so does a pack's poll, whose unit shares this link.
        """
        return await async_link_back(
            self._unit, field_address("device_type_code").address
        )

    async def _async_update_components(self, names: tuple[str, ...]) -> UpdateReport:
        """Refresh each named component, collecting per-component failures.

        A dead link fails the whole poll, because retrying the remaining
        components would only multiply the timeout. Anything else is recorded
        against the one component that raised it and the poll carries on: a
        Sungrow inverter answers a different subset of its map depending on
        model, wiring and firmware, so a block that does not answer is normal
        operation rather than a failure of the device.

        A lost connection gets one retry per component first, because it is
        not always a dead link. fwitten's SH10RT-V112 times out on its three
        firmware strings over its own LAN port and then **closes the session**,
        so without a retry the next read in the tier reports a lost connection
        and the whole tier is abandoned -- enough to keep an entry from ever
        setting up. The retry reconnects.

        A block that still gets no answer, or loses the link again, is waited
        out before the next one is asked (`async_link_back`), and fails alone
        if the inverter answers after it. A link that is really dead does not
        come back, and the poll ends.

        A block that answered before and got no answer is asked once more once
        the link is back. An SH10RT-V112 on P023 resets a lone client's session
        every 6 to 16 minutes, the read in flight timing out, while every block
        answers with the polling held off (#826): the second ask reads it on
        the new session. A block that never answered is not asked again here,
        so a silent one costs one timeout, as behind a proxy it must (#813).
        """
        updated: set[str] = set()
        failed: dict[str, ModbusError] = {}
        for name in names:
            # Asked per component rather than once per tier, so a string read
            # by an earlier component gates a later one -- which is how
            # `async_update_firmware` learns 2582 before deciding on 13250.
            if name in self.skipped_components():
                # Neither updated nor failed: never asked. Its entities do not
                # exist, because the same table took their capability away.
                continue
            if self._skips(name):
                # Refused, or silent, before it ever answered (`RefusalMemory`).
                continue
            err = await self._async_attempt(name)
            if _no_answer(err):
                await self._async_require_link(err)
                if name in self._answered:
                    _LOGGER.debug("%s got no answer, asking again: %s", name, err)
                    err = await self._async_attempt(name)
                    if _no_answer(err):
                        await self._async_require_link(err)
            if err is not None:
                _LOGGER.debug("%s failed to refresh: %s", name, err)
                failed[name] = err
                # Reaching here after no answer means the link came back.
                self._note_failure(name, err, link_answered=_no_answer(err))
            else:
                updated.add(name)
                self._note_answer(name)
        self._note_counters(updated)
        return UpdateReport(frozenset(updated), failed)
