"""Data update coordinator for the Sungrow Modbus integration."""

from __future__ import annotations

from collections.abc import AsyncIterator, Awaitable, Callable, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import timedelta
import logging
from typing import Any

from modbus_connection import (
    ModbusConnectionError,
    ModbusError,
    ModbusExceptionError,
    ModbusTimeoutError,
    ServerDeviceBusyError,
)

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_NAME
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util.hass_dict import HassKey
from sungrow_modbus import (
    COMPONENTS,
    MANUFACTURER,
    TIER_COMPONENTS,
    Capability,
    Inverter,
    SungrowInverter,
    SungrowStringInverter,
    UpdateReport,
)
from sungrow_modbus.battery.device import SungrowBattery
from sungrow_modbus.device import says_absent
from sungrow_modbus.energybridge.device import (
    FAST as ENERGYBRIDGE_FAST,
    SLOW as ENERGYBRIDGE_SLOW,
)
from sungrow_modbus.hybrid_inverter.capabilities import (
    LINE_VOLTAGE_OUTPUT_TYPE,
    WITHHELD_FROM,
)
from sungrow_modbus.hybrid_inverter.device import skipped_on_firmware
from sungrow_modbus.hybrid_inverter.registers import HISTORY_FIRST_YEAR, HISTORY_YEARS
from sungrow_modbus.model import SETTLES_NOTHING
from sungrow_modbus.wallbox.device import FAST as WALLBOX_FAST, SLOW as WALLBOX_SLOW

from . import silent_blocks
from .const import CONF_MODE, DOMAIN, MODE_DEVICES, MODE_DIAGNOSTICS

_LOGGER = logging.getLogger(__name__)

#: The inverter's own phase voltages, 5019-5021: phase to neutral, except on
#: a 3P3L inverter, where they are line to line.
PHASE_VOLTAGES = frozenset({"phase_a_voltage", "phase_b_voltage", "phase_c_voltage"})

#: Register field name to the component holding it. Field names are unique
#: across components, which the library's tests assert.
FIELD_COMPONENTS: dict[str, str] = {
    name: attribute
    for attribute, component in COMPONENTS.items()
    for name in vars(component)
    if not name.startswith("_") and name not in {"register_space", "declared_fields"}
}

#: Component to the tier it belongs to. The interval is a setting, so what
#: is fixed is which tier a component is in, not how often that is read.
COMPONENT_TIERS: dict[str, str] = {
    component: tier
    for tier, components in TIER_COMPONENTS.items()
    for component in components
}


class PausableCoordinator:
    """Lets a diagnosis or capability test have the link to itself for a while.

    A mixin rather than a base class because the inverter's tier coordinator
    and `SungrowSubDeviceCoordinator` share nothing else: each subclasses Home
    Assistant's `DataUpdateCoordinator` on its own. What they do share is the
    entry's link -- one serialized connection -- so a pause that covered only
    one of them would not be a pause at all.
    """

    data: Any
    last_update_success: bool
    config_entry: ConfigEntry

    @property
    def paused(self) -> bool:
        """Whether a diagnosis has the link, and a poll reads nothing."""
        runtime = getattr(self.config_entry, "runtime_data", None)
        return bool(getattr(runtime, "polling_paused", False))

    def just_read(self, component: str) -> bool:
        """Whether the last poll read this component, so its values are new.

        `data` alone cannot say: a paused poll returns the last report again,
        and a poll that failed as a whole leaves it in place.
        """
        return (
            self.last_update_success
            and not self.paused
            and self.data is not None
            and component in self.data.updated
        )

    def _skip_while_paused(self) -> UpdateReport | None:
        """Return what to report while paused, or None to go ahead and poll.

        Returns the last report rather than raising `UpdateFailed`, so a paused
        entry looks like one whose values are a little old -- which is what it
        is -- and not like one that has lost its inverter.
        """
        if not self.paused:
            return None
        return self.data if self.data is not None else UpdateReport()


#: Polls in a row a component that has answered before may fail in a way
#: that settles nothing (`TransitionLog.ridden_out`) and keep its entities
#: available on its last value. One busy answer took every control on Omar's
#: control dashboard away, while the block answered every round with the
#: entry's own polling held off
#: (`.wiki/wiki/queries/does-a-busy-winet-s-refuse-with-0x04.md`).
#: Counted in polls, so the value it keeps is at most this many of its tier's
#: intervals old. Any other failure takes the entities away at once.
UNSETTLED_POLLS = 3

#: Where the device vouches that the link came back after a block got no
#: answer, which the hybrid inverter does (`SungrowInverter.async_link_back`:
#: a dead link raises and never reaches the report), a timeout or lost
#: connection of a component that answered before says nothing about it
#: either, and is ridden out like `SETTLES_NOTHING`. Elsewhere a timeout may
#: be the whole device gone, so it takes the entities away at once. An
#: SH10RT-V112 on P023 resets a lone client's session every 6 to 16 minutes
#: under steady polling, the read in flight timing out, while every block
#: answers with the polling held off (#826, T-265 (Ride out session resets));
#: its entities blinked unavailable and a one-block tier raised
#: `no_block_answered` each time. A pack's unit shares that session, so its
#: coordinator asks the inverter the same question
#: (`SungrowBatteryCoordinator._async_ask_again`).
RIDDEN_OUT: tuple[type[ModbusError], ...] = (
    *SETTLES_NOTHING,
    ModbusTimeoutError,
    ModbusConnectionError,
)


class TransitionLog:
    """Decide which components are lost, and log each change exactly once.

    A mixin beside `PausableCoordinator`, shared by every coordinator whose
    poll reports per component (`log-when-unavailable` on the quality scale).
    A component is **lost** -- its entities unavailable -- from a failure that
    is an answer (a refusal) or no answer at all, from a failure before it ever
    answered, or after `UNSETTLED_POLLS` polls in a row of failures that settle
    nothing (`ridden_out`); it is found again when it answers. A subclass calls
    `_init_transitions` in its `__init__` and `_log_transitions` after each
    poll.
    """

    name: str
    logger: logging.Logger
    _failing: set[str]
    _answered: set[str]
    _unsettled: dict[str, int]
    _causes: dict[str, ModbusError]

    #: What a component that answered before may fail with for
    #: `UNSETTLED_POLLS` polls and keep its entities: answers that settle
    #: nothing everywhere, silence too where the device vouches for the link
    #: (`RIDDEN_OUT`).
    ridden_out: tuple[type[ModbusError], ...] = SETTLES_NOTHING

    def _init_transitions(self) -> None:
        self._failing = set()
        self._answered = set()
        self._unsettled = {}
        self._causes = {}

    def answering(self, component: str) -> bool:
        """Whether the entities reading this component are available."""
        return component in self._answered and component not in self._failing

    def _keeps_values(self, report: UpdateReport) -> bool:
        """Whether a block that failed this poll keeps its entities all the same.

        A tier may hold one block only (`realtime_input`): its busy answers
        are `UNSETTLED_POLLS`' to count, so one does not take the tier away.
        Asked after `_log_transitions`.
        """
        return any(self.answering(name) for name in report.failed)

    def _log_transitions(self, report: UpdateReport) -> None:
        """Fold this poll's report in, logging each component lost or found."""
        for name in report.updated:
            self._answered.add(name)
            self._unsettled.pop(name, None)
            self._causes.pop(name, None)
            if name in self._failing:
                self._failing.discard(name)
                self.logger.info("%s: %s is answering again", self.name, name)
        for name, cause in report.failed.items():
            if cause is self._causes.get(name):
                # Carried over from a poll that did not ask again (the
                # wallbox's slow block): already counted.
                continue
            self._causes[name] = cause
            if name in self._answered and isinstance(cause, self.ridden_out):
                count = self._unsettled.get(name, 0) + 1
                self._unsettled[name] = count
                if count < UNSETTLED_POLLS:
                    self.logger.debug(
                        "%s: %s answered %s, keeping its last value (%d of %d)",
                        self.name,
                        name,
                        cause,
                        count,
                        UNSETTLED_POLLS,
                    )
                    continue
            if name not in self._failing:
                self._failing.add(name)
                if name not in self._answered and says_absent(cause):
                    # The device says the block is not there, from the start:
                    # what a WiNet-S says of several on every setup. Given up
                    # until the entry reloads (`entry_setup.polled`): 0x02 at
                    # once, 0x00 only after `SILENT_AFTER` in a row
                    # (`RefusalMemory`), so no warning either way.
                    self.logger.debug(
                        "%s: %s is not there (%s)",
                        self.name,
                        name,
                        cause,
                    )
                    continue
                self.logger.warning(
                    "%s: %s did not answer, its entities are unavailable: %s",
                    self.name,
                    name,
                    cause,
                )


class InverterCoordinator[DeviceT: Inverter](
    PausableCoordinator, TransitionLog, DataUpdateCoordinator[UpdateReport]
):
    """Poll one group of an entry's own inverter's registers, hybrid or string.

    What both kinds share: the device registry entry, built from the identity
    block both answer, and how a failed poll is put into words. What only the
    hybrid does after a poll is `SungrowDataUpdateCoordinator`'s.
    """

    config_entry: SungrowConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: SungrowConfigEntry,
        device: DeviceT,
        poll: Callable[[], Awaitable[UpdateReport]],
        interval: timedelta,
    ) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=entry.title,
            update_interval=interval,
        )
        self.device = device
        self._poll = poll
        #: The address, and the path register 6100 measured, shown under the
        #: firmware on the device page. Set by setup before registration.
        self.connection: str | None = None
        #: What 6100 said of the path (`route.route_key`), or None.
        self.route: str | None = None
        #: The WiNet-S's web interface, the device page's *Visit* link.
        self.web_interface: str | None = None
        self._init_transitions()
        self._reload_scheduled = False

    @property
    def device_info(self) -> dr.DeviceInfo:
        """Describe the inverter for the device registry."""
        serial = self.device.serial_number
        assert serial is not None
        identity = self.device.identity
        return dr.DeviceInfo(
            identifiers={(DOMAIN, serial)},
            manufacturer=MANUFACTURER,
            model=self.device.model,
            serial_number=serial,
            # The version that moves with an update: 13250
            # (`SAPPHIRE-H_B001.V000.P020`), then 2582 where 13250 is not
            # read. 4954's ARM string stays put across updates, so it is only
            # the last resort, and all an SG offers.
            sw_version=getattr(self.device, "inverter_firmware", None)
            or getattr(self.device, "firmware", None)
            or identity.arm_software
            or None,
            hw_version=self.connection,
            configuration_url=self.web_interface,
            # Only where the user chose one. Absent, Home Assistant falls
            # back to the entry title, which is the model -- and two SH10RTs
            # then produce one id and one `..._2`, the suffix recording click
            # order. The name step asks for something better, but only where
            # there is more than one inverter to tell apart, so most entries
            # carry no name here and behave exactly as they did before.
            **(
                {"name": name}
                if (name := self.config_entry.data.get(CONF_NAME))
                else {}
            ),
        )

    async def _async_update_data(self) -> UpdateReport:
        """Poll the inverter, unless a diagnosis has asked for the link."""
        if (paused := self._skip_while_paused()) is not None:
            return paused
        try:
            report = await self._poll()
        except ModbusConnectionError as err:
            # Say what it usually is. A Sungrow accepts very few simultaneous
            # Modbus sessions, so by far the most common cause of a dropped
            # connection is a second client -- the YAML package still running,
            # another Home Assistant, EVCC, a logger -- rather than a fault.
            # The bare message ("Connection lost before response was
            # received") sends people looking at their network instead.
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="connection_lost",
                translation_placeholders={"error": str(err)},
            ) from err
        except ModbusError as err:
            # A timeout on the whole device lands here; a single block that
            # failed while the device is alive is reported per component
            # instead.
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="communication_error",
                translation_placeholders={"error": str(err)},
            ) from err

        self._log_transitions(report)
        if self._nothing_answered(report) and not self._keeps_values(report):
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="no_block_answered",
            )
        self._async_after_poll()
        return report

    @callback
    def _async_after_poll(self) -> None:
        """React to a poll that answered; nothing, unless a kind needs it."""

    def _nothing_answered(self, report: UpdateReport) -> bool:
        """Whether this poll got no answer worth keeping the entry up for."""
        return not report.updated


class SungrowDataUpdateCoordinator(InverterCoordinator[SungrowInverter]):
    """Poll one group of a hybrid's registers, and recheck what it has."""

    ridden_out = RIDDEN_OUT

    @callback
    def _async_after_poll(self) -> None:
        """Reload the entry when the firmware moved or a capability appeared.

        And tell the owner about blocks the device gave up as silent
        (`silent_blocks`), which asks for a diagnosis.
        """
        silent_blocks.async_report(
            self.hass,
            self.config_entry,
            self.device.firmware,
            silent_blocks.worth_reporting(
                self.device.silent_components, self.device.capabilities()
            ),
        )
        self._async_recheck_capabilities()

    @callback
    def _async_recheck_capabilities(self) -> None:
        """Reload the entry if the device turns out to have more than we thought.

        Capabilities are probed once, after the first poll, because the entity
        list is built from them. A block that missed *that particular* poll
        therefore costs its entities until something probes again — and on a
        Sungrow a block missing a poll is ordinary rather than exceptional, so
        that is a real way to lose MPPT3 until the next restart.

        Failing setup instead would be worse: some measuring points are never
        forwarded over a WiNet-S, so an entry could then never finish setting
        up at all.

        So does a change in what the entry's own capability test watched work
        (`DiagnosisRunner.reload_wanted`), either way, once no run is going and
        auto repeat is off.

        Otherwise only **growth** reloads. A capability disappearing is far more likely
        to be one unlucky read than hardware being unplugged, and reloading on
        that would turn a blip into entity-registry churn.
        """
        if self._reload_scheduled:
            return
        runtime = getattr(self.config_entry, "runtime_data", None)
        if runtime is None:
            # Still inside the first refresh; capabilities are resolved just
            # after it, from exactly this data.
            return
        if changed := self._firmware_changed(runtime.firmware):
            self._reload_scheduled = True
            _LOGGER.info(
                "%s now runs firmware %s; reloading, since what is read and "
                "which entities exist were decided from the firmware",
                self.name,
                changed,
            )
            self.hass.config_entries.async_schedule_reload(self.config_entry.entry_id)
            return
        if self._new_year(runtime):
            self._reload_scheduled = True
            _LOGGER.info(
                "%s: the inverter's clock is in a new year; reloading, so the "
                "year's energy sensors are created",
                self.name,
            )
            self.hass.config_entries.async_schedule_reload(self.config_entry.entry_id)
            return
        runner = runtime.diagnosis
        if (
            getattr(runner, "reload_wanted", False)
            and not runner.state.running
            and not runner.continuous.active
        ):
            # Not while a run goes or auto repeat holds its leave: a reload
            # ends both, and auto repeat is never resumed.
            self._reload_scheduled = True
            _LOGGER.info(
                "%s: its capability test changed what it watched work; "
                "reloading, so those controls are created or removed",
                self.name,
            )
            self.hass.config_entries.async_schedule_reload(self.config_entry.entry_id)
            return
        # What its own test watched work comes in by the reload above, when
        # nothing is running.
        gained = (
            self.device.capabilities()
            - runtime.capabilities
            - self.device.confirmed_here
        )
        # A control setup withheld comes back only because the read that
        # withheld it was missed this time, so it is not growth.
        gained -= {
            control
            for control, withheld_by in WITHHELD_FROM.items()
            if withheld_by in runtime.capabilities
        }
        if not gained:
            return
        self._reload_scheduled = True
        _LOGGER.info(
            "%s answered for %s after setup had decided it could not; "
            "reloading so those entities are created",
            self.name,
            ", ".join(sorted(c.value for c in gained)),
        )
        self.hass.config_entries.async_schedule_reload(self.config_entry.entry_id)

    def _new_year(self, runtime: SungrowRuntimeData) -> bool:
        """Whether the inverter's clock went on by one year since setup.

        By exactly one: any other step is a clock being set or a misread. Only
        where the inverter keeps its energy by the year.
        """
        year = self.device.field("system_clock_year")
        return (
            Capability.ENERGY_HISTORY in runtime.capabilities
            and runtime.clock_year is not None
            and isinstance(year, int)
            and year == runtime.clock_year + 1
            and year < HISTORY_FIRST_YEAR + HISTORY_YEARS
        )

    def _firmware_changed(self, at_setup: tuple[str | None, str | None]) -> str | None:
        """Name the firmware string that differs from setup's, or None.

        Only a string read both times is compared. One missing now is a missed
        read, not a downgrade to nothing; one missing at setup and present now
        is a dongle answering empty one time and text the next, and reloading
        on it would let a flaky path reload the entry every slowest poll.
        """
        for before, now in zip(at_setup, self.device.firmware_strings, strict=True):
            if before is not None and now is not None and now != before:
                return now
        return None


def nothing_answered(report: UpdateReport) -> bool:
    """Whether a poll heard nothing: no block read, and no block refused.

    A refused block is the device answering, so its entities do not exist and
    the entry stays up. A busy answer (0x06, ask me later) is an exception
    response and no answer about the block: a tier that heard only that has
    heard nothing.
    """
    return not report.updated and not all(
        isinstance(err, ModbusExceptionError)
        and not isinstance(err, ServerDeviceBusyError)
        for err in report.failed.values()
    )


class SungrowStringInverterCoordinator(InverterCoordinator[SungrowStringInverter]):
    """Poll one group of an SG's registers.

    Nothing after a poll: an SG has no capability table and no firmware gate,
    so there is nothing a poll can find that setup decided otherwise.
    """

    def _nothing_answered(self, report: UpdateReport) -> bool:
        """Whether no block answered, a refusal counting as an answer.

        An SG's tiers hold one or two blocks, and a model may refuse all of
        one -- an RS the meter block its source calls undocumented. That is
        the device answering, so its entities do not exist and the entry
        stays up; only a tier that heard nothing at all fails.
        """
        return nothing_answered(report)


#: Where `hass.data` keeps the growth a sub-device already reloaded for.
GROWTH_RELOADS: HassKey[set[tuple[str, str, str]]] = HassKey(f"{DOMAIN}_growth_reloads")


class SungrowSubDeviceCoordinator(
    PausableCoordinator, TransitionLog, DataUpdateCoordinator[UpdateReport]
):
    """Poll one device that lives behind the inverter's endpoint.

    The SBR pack and the wallbox are different hardware with different
    registers and different polling rhythms, and almost everything else about
    them is the same: both are reached through the inverter's connection, both
    hang off it in the interface, both are identified by **its** serial with a
    suffix because neither reports a usable one of its own, and both turn a
    `ModbusError` into an `UpdateFailed` that names which device failed.

    The device is `self.device`, as on the inverter's coordinator, and the
    subclasses hold only what genuinely differs: how a model name is found,
    and how often each block is worth reading.
    """

    config_entry: SungrowConfigEntry

    kind: str
    """The suffix on the inverter's serial, the noun in this coordinator's
    name, and the word an error message uses. One string, three jobs, so they
    cannot disagree."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: SungrowConfigEntry,
        device: Any,
        inverter: SungrowInverter | None,
        interval: timedelta,
    ) -> None:
        """Initialize the coordinator.

        `inverter` is `None` for a wallbox that is an entry of its own: there
        is no inverter to take an identity from or to hang the device on.
        """
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{entry.title} {self.kind}",
            update_interval=interval,
        )
        self.device = device
        self._inverter = inverter
        self._init_transitions()
        self._reload_scheduled = False

    def _grew(self, runtime: SungrowRuntimeData) -> str | None:
        """Name what this device answers now that setup decided it had not."""
        return None

    @callback
    def _async_recheck(self) -> None:
        """Reload the entry if the device turns out to have more than setup saw.

        What entities a sub-device gets is decided from its first read, and
        one lost read there would otherwise cost them until the next reload:
        the inverter's rule (`_async_recheck_capabilities`), for the same
        reason. Only growth reloads; nothing ever removes an entity.
        """
        if self._reload_scheduled:
            return
        runtime = getattr(self.config_entry, "runtime_data", None)
        if runtime is None:
            # Still inside the first refresh, which setup decides from.
            return
        if (gained := self._grew(runtime)) is None:
            return
        self._reload_scheduled = True
        # Once per finding and run of Home Assistant: a block that reads
        # empty at every setup and full afterwards would reload for ever.
        done: set[tuple[str, str, str]] = self.hass.data.setdefault(
            GROWTH_RELOADS, set()
        )
        key = (self.config_entry.entry_id, self.kind, gained)
        if key in done:
            _LOGGER.warning(
                "%s answers for %s, which the setup after a reload missed "
                "again; reload the integration to get those entities",
                self.name,
                gained,
            )
            return
        done.add(key)
        _LOGGER.info(
            "%s answered for %s after setup had decided it could not; "
            "reloading so those entities are created",
            self.name,
            gained,
        )
        self.hass.config_entries.async_schedule_reload(self.config_entry.entry_id)

    @property
    def inverter_serial(self) -> str:
        """Return the serial that identifies this device's entities.

        The **inverter's**, not this device's, and public because the entities
        need it: an SBR reports no serial anywhere in its register band, so
        the only stable identity it has is the inverter it is reached through.
        A wallbox read through an inverter's dongle is keyed the same way; its
        own serial (input registers 21201-21206) is shown on its device page
        and decides whether a wallbox entry of its own already reads it.
        """
        if self._inverter is None:
            # A wallbox that is an entry of its own: it has nothing to be
            # identified by but its own serial, which setup reads before any
            # entity exists and refuses to go on without.
            assert self.own_serial is not None
            return self.own_serial
        serial = self._inverter.serial_number
        assert serial is not None
        return serial

    def entity_unique_id(self, key: str) -> str:
        """Return the unique id of this device's entity with this key."""
        return f"{self.inverter_serial}_{key}"

    def _model(self) -> str | None:
        """Return this device's model name, or None if it cannot be read."""
        raise NotImplementedError

    @property
    def device_info(self) -> dr.DeviceInfo:
        """Describe the device, hung off the inverter it is reached through.

        Its own device rather than more entities on the inverter's, because it
        is its own hardware with its own firmware and its own failure -- a
        dongle can lose the pack's cell block while the inverter answers
        everything. `via_device_id` is what puts it under the inverter in the
        interface, which is also where it sits physically.

        Identified by the **inverter's** serial with a suffix, for both. An
        SBR reports no serial anywhere in the 10740-10789 band, which the
        diagnosis reads whole. A wallbox does report one, at input registers
        21201-21206, and shows it as its `serial_number`; behind a dongle the
        identifier stays the inverter's. A wallbox entry of its own has no
        inverter, and is identified by that serial instead.
        """
        serial = self.inverter_serial
        model = self._model()
        label = type(self).kind.capitalize()
        via = self.config_entry.runtime_data.inverter_device_id
        # Passed to the constructor, never set by key: from 2026.11
        # `DeviceInfo` is a dataclass, and item access on it is deprecated.
        # Left out, not None, when there is no inverter device to hang it on.
        via_device: dict[str, Any] = {} if via is None else {"via_device_id": via}
        return dr.DeviceInfo(
            identifiers={(DOMAIN, f"{serial}-{self.kind}")},
            manufacturer=MANUFACTURER,
            model=model or label,
            name=model or self.kind.replace("_", " ").capitalize(),
            serial_number=self.own_serial,
            **via_device,
        )

    #: The device's own serial, where it reports one. Read once at setup.
    own_serial: str | None = None

    @asynccontextmanager
    async def _reading(self) -> AsyncIterator[None]:
        """Turn a Modbus failure into an `UpdateFailed` that names the device.

        The two cases stay separate because they mean different things: a lost
        connection is about the link and will take the next poll with it, while
        an exception is about this device and this register.
        """
        try:
            yield
        except ModbusConnectionError as err:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="device_connection_lost",
                translation_placeholders={"device": self.kind, "error": str(err)},
            ) from err
        except ModbusError as err:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="device_read_error",
                translation_placeholders={"device": self.kind, "error": str(err)},
            ) from err


#: The most stacks Sungrow puts in parallel, so the last one's number.
MOST_PACKS = 4


def further_pack_kind(number: int) -> str:
    """Return the `kind` of the stack at this place in the row, from the second."""
    return f"{SungrowBatteryCoordinator.kind}_{number}"


class SungrowBatteryCoordinator(SungrowSubDeviceCoordinator):
    """Poll an SBR pack's own registers, on its own unit.

    One coordinator, not four. The pack has no tiers: fifteen fields in
    seventeen registers, two reads (three once a per-module entity is
    enabled), all of them things that move slowly -- a
    state of charge, a temperature, two lifetime counters. It follows the
    inverter's *medium* interval so that a house which has turned everything
    down does not get a battery polled faster than its inverter.

    It shares the inverter's connection, because everything one config entry
    points at that host and port is serialized behind a single link. That is
    not a limitation to work around: a Sungrow accepts very few simultaneous
    sessions, and a second connection for the battery would compete with the
    inverter for one.
    """

    kind = "battery"

    #: The inverter vouches for the link (`_async_ask_again`).
    ridden_out = RIDDEN_OUT

    created_cells: bool | None = None
    """Whether the cell block gave setup a reading worth building on.

    None until setup has decided. Apart from the pack itself because the two
    fail separately. Measured both ways a dongle loses the cell data -- a
    refusal at one house, zeros at another -- and zeros are the dangerous one:
    they decode to values, so granting on them would create eight entities
    reporting 0 V and module 0 forever, with nothing that ever removes one.
    """

    created_modules: tuple[int, ...] = ()
    """The fitted modules setup made entities for, read once like the cells."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: SungrowConfigEntry,
        device: SungrowBattery,
        inverter: SungrowInverter,
        interval: timedelta,
        number: int = 1,
    ) -> None:
        """Initialize the coordinator of the stack at this place in the row.

        The first keeps the names a single one has always had. A further one
        carries its number in all three jobs of `kind`, and in its entities'
        unique ids (`entity_unique_id`).
        """
        self.number = number
        if number > 1:
            self.kind = further_pack_kind(number)
        super().__init__(hass, entry, device, inverter, interval)

    def entity_unique_id(self, key: str) -> str:
        """Return an entity's unique id: `{serial}_battery_2_pack_voltage`."""
        if self.number == 1:
            return super().entity_unique_id(key)
        return super().entity_unique_id(
            f"{self.kind}_{key.removeprefix(f'{type(self).kind}_')}"
        )

    def _model(self) -> str | None:
        """Name the pack from its capacity, which is all it tells anyone.

        The capacity comes from the *inverter*, not the pack, and only as a
        float -- anything else means the register did not answer, and a guess
        at the model from a missing capacity would be a label nobody could
        correct. The battery's firmware string says which family to look in.

        A further stack has none: 5639 is the sum of them all, and two SBR096
        sum to an SBR192.
        """
        if self.number > 1:
            return None
        assert self._inverter is not None
        capacity = self._inverter.field("battery_capacity_high_precision")
        model: str | None = self.device.model(
            capacity if isinstance(capacity, float) else None,
            self._inverter.field("battery_firmware_version"),
        )
        return model

    #: Whether the module block is polled once setup's question is answered:
    #: only while one of the modules' entities is enabled (`entry_subdevices`).
    poll_modules_wanted = False

    #: Whether the module block has yet to answer. Setup reads it once to
    #: count the modules, and a read lost there is asked again until one
    #: answers: a refusal is an answer, a timeout is not.
    modules_unread = False

    #: How many polls ask again for a module block that never answers: a
    #: read lost at a restart is back within one or two, and a block a dongle
    #: never forwards must not cost a timeout on every poll for good.
    MODULE_RETRIES = 5
    _module_tries = 0

    async def _async_update_data(self) -> UpdateReport:
        """Poll the pack, tolerating either block failing on its own."""
        if (paused := self._skip_while_paused()) is not None:
            return paused
        async with self._reading():
            report: UpdateReport = await self.device.async_update()
            report = await self._async_ask_again(report)
        self._log_transitions(report)
        self.settle_modules(report)
        self._async_recheck()
        return report

    async def _async_ask_again(self, report: UpdateReport) -> UpdateReport:
        """Ask once more for a block the inverter's session reset took.

        The pack is read over the inverter's connection, and an SH10RT-V112
        resets a lone client's session every few minutes: the read in flight
        then times out or loses the connection, the pack's as readily as the
        inverter's (#826). So, as the inverter's own poll does: wait until
        the inverter answers again, then ask the blocks that answered before
        once more in this poll. An inverter that does not answer raises, and
        the pack is unavailable with it. What still fails after that is in
        the report, and kept for `UNSETTLED_POLLS` polls (`ridden_out`).
        """
        lost = tuple(
            name
            for name, cause in report.failed.items()
            if name in self._answered
            and isinstance(cause, (ModbusTimeoutError, ModbusConnectionError))
        )
        if not lost or self._inverter is None:
            return report
        if not await self._inverter.async_link_back():
            raise ModbusConnectionError(str(report.failed[lost[0]]))
        self.logger.debug("%s: %s got no answer, asking again", self.name, lost)
        again: UpdateReport = await self.device.async_update(only=lost)
        if (
            any(
                isinstance(cause, (ModbusTimeoutError, ModbusConnectionError))
                for cause in again.failed.values()
            )
            and not await self._inverter.async_link_back()
        ):
            raise ModbusConnectionError(str(next(iter(again.failed.values()))))
        return report | again

    def settle_modules(self, report: UpdateReport) -> None:
        """Stop asking for the module block once it has answered either way."""
        error = report.failed.get("modules")
        answered = "modules" in report.updated or isinstance(
            error, ModbusExceptionError
        )
        if self.device.poll_modules and not answered:
            self._module_tries += 1
            self.modules_unread = self._module_tries <= self.MODULE_RETRIES
            if not self.modules_unread:
                self.device.poll_modules = self.poll_modules_wanted
        elif answered:
            self._module_tries = 0
            if self.modules_unread:
                self.modules_unread = False
                self.device.poll_modules = self.poll_modules_wanted

    def _grew(self, _runtime: SungrowRuntimeData) -> str | None:
        """Name the cell block or the modules setup's first read missed."""
        if self.created_cells is None:
            return None
        if self.device.has_cell_data and not self.created_cells:
            return "its cell data"
        more = set(self.device.modules.fitted_modules) - set(self.created_modules)
        if more:
            return "module " + ", ".join(str(module) for module in sorted(more))
        return None


class SungrowTieredCoordinator(SungrowSubDeviceCoordinator):
    """Poll a device's fast block every firing and the rest every `SLOW_EVERY`.

    **Two intervals, not one**, for a device with a block that changes while
    it works and blocks that change when somebody reconfigures it: a
    wallbox's live block against its ratings, an EnergyBridge's power against
    its identity and counters. It fires on the inverter's *fast* tier and
    reads only `fast`, refreshing `slow` every `SLOW_EVERY` firings -- reading
    a rated current every ten seconds would spend a Sungrow's scarce session
    time on a value that cannot change.
    """

    #: The components read on every firing, and the ones read every
    #: `SLOW_EVERY`. Set by each subclass from its device module.
    fast: tuple[str, ...] = ()
    slow: tuple[str, ...] = ()

    #: How many fast polls pass before the slow components are read again.
    #:
    #: 30 on the default 10-second tier is five minutes, which is about how
    #: quickly a person who has just changed a setting in Sungrow's app would
    #: like to see it. The slow blocks are also read on the first poll, so
    #: nothing waits five minutes to appear.
    SLOW_EVERY = 30

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        """Initialize the coordinator, and the counter the rhythm turns on."""
        super().__init__(*args, **kwargs)
        self._polls = 0
        #: Whether a slow read fell due while the link was gone.
        self._slow_owed = False
        #: How often the slow block has been read: the settings are new only then.
        self.slow_reads = 0

    def _link_lost(self, report: UpdateReport) -> bool:
        """Whether this poll lost the link, so the slow block is not asked.

        Never here: a device behind a dongle shares the dongle's link, which
        the inverter's own polls keep.
        """
        return False

    async def _async_update_data(self) -> UpdateReport:
        """Poll the fast block, and the rest every `SLOW_EVERY` firings."""
        if (paused := self._skip_while_paused()) is not None:
            # Deliberately before the counter moves. A paused firing is not a
            # poll, and letting it advance `_polls` would drift the slow block
            # out of its every-nth rhythm for the rest of the entry's life.
            return paused
        due = self._slow_owed or self._polls % self.SLOW_EVERY == 0
        self._polls += 1
        async with self._reading():
            report: UpdateReport = await self.device.async_update(only=self.fast)
            self._slow_owed = due and self._link_lost(report)
            due = due and not self._slow_owed
            if due:
                slow: UpdateReport = await self.device.async_update(only=self.slow)
                if not slow.failed:
                    self.slow_reads += 1
                report = report | slow
        # A slow component that was not read this time keeps the values it
        # had, so it must not be reported as failed -- an entity would go
        # unavailable for four minutes out of five. Only the slow components'
        # verdicts are carried: a fast one was just read, and an old failure
        # of it kept here would hold its entities unavailable after the link
        # is back, until the next slow read.
        if not due and self.data is not None:
            slow_failed = {
                name: err
                for name, err in self.data.failed.items()
                if name not in self.fast
            }
            report = UpdateReport(
                updated=report.updated | (self.data.updated - set(self.fast)),
                failed={**slow_failed, **report.failed},
            )
        self._log_transitions(report)
        return report


class SungrowWallboxCoordinator(SungrowTieredCoordinator):
    """Poll a wallbox's own registers, on its own unit.

    Eighteen fields change while a car is charging and fourteen when somebody
    reconfigures it, so the live block is the fast tier
    (`SungrowTieredCoordinator`).

    Its unit is either behind an inverter entry's endpoint (unit 3 through a
    WiNet-S) or, for a wallbox entry of its own, at the wallbox's own address
    over TLS (unit 248). This class does not care which.
    """

    kind = "wallbox"
    fast = WALLBOX_FAST
    slow = WALLBOX_SLOW

    #: Called after `UNSETTLED_POLLS` polls in a row without an answer. Set
    #: where the wallbox is an entry of its own, which may have another
    #: address to try (`wallbox_address`).
    on_silent: Callable[[], None] | None = None
    _silent_polls = 0

    #: Firings to let pass after the first, second, third and every later loss
    #: of the wallbox's own link: on the 10-second tier the next poll, 30 s,
    #: a minute and five minutes. A new session at every poll could keep
    #: putting another client out, or meet a port that refuses connections
    #: opened in quick succession (`.wiki/wiki/entities/device-wallbox.md`);
    #: an iHomeManager regulating a charge is such a client (#816).
    RECONNECT_FIRINGS = (0, 2, 5, 29)
    #: Polls the link has to hold before the next loss counts as the first
    #: again. Not one: two clients taking turns both get a poll through.
    HELD_POLLS = 30
    _losses = 0
    _held = 0
    _wait = 0

    async def _async_update_data(self) -> UpdateReport:
        """Poll as the tiers say, and count the polls nothing answered.

        A lost link or a timeout may fail the poll or only name the block. A
        refusal is an answer, and a firing paused for a diagnosis is no poll.
        """
        if self._wait and self.data is not None and not self.paused:
            # Not asked: the last report stands, its entities unavailable.
            self._wait -= 1
            waiting: UpdateReport = self.data
            return waiting
        before = self._polls
        try:
            report: UpdateReport = await super()._async_update_data()
        except UpdateFailed:
            self._count_silence(True)
            raise
        if self._polls != before:
            lost = self._lost(report)
            self._pace_reconnects(lost)
            self._count_silence(lost)
        return report

    def _lost(self, report: UpdateReport) -> bool:
        """Whether nothing of the fast block came back, not even a refusal."""
        return all(
            isinstance(
                report.failed.get(name), (ModbusConnectionError, ModbusTimeoutError)
            )
            for name in self.fast
        )

    def _link_lost(self, report: UpdateReport) -> bool:
        """Leave the slow block for later: each of its reads would reconnect.

        Not on the first poll, which setup decides from, and not behind a
        dongle, whose link is the inverter's.
        """
        return self._inverter is None and self.data is not None and self._lost(report)

    def _pace_reconnects(self, lost: bool) -> None:
        """Set how long the wallbox is left alone after losing its own link."""
        if self._inverter is not None:
            return
        if not lost:
            self._held += 1
            if self._held >= self.HELD_POLLS:
                self._losses = 0
            return
        self._held = 0
        self._wait = self.RECONNECT_FIRINGS[
            min(self._losses, len(self.RECONNECT_FIRINGS) - 1)
        ]
        self._losses += 1
        if self._wait and self.update_interval is not None:
            _LOGGER.info(
                "%s: lost the wallbox's link %d times; next try in %.0f s. Another "
                "client, an iHomeManager for example, may be using it",
                self.name,
                self._losses,
                (self._wait + 1) * self.update_interval.total_seconds(),
            )

    @callback
    def _count_silence(self, silent: bool) -> None:
        """Say so once the wallbox has been silent for long enough."""
        self._silent_polls = self._silent_polls + 1 if silent else 0
        if self._silent_polls >= UNSETTLED_POLLS and self.on_silent is not None:
            self._silent_polls = 0
            self.on_silent()

    async def _async_setup(self) -> None:
        """Read the wallbox's serial once, because it cannot change.

        Behind a dongle it is only shown, so a failed read leaves the device
        without one. A wallbox that is an entry of its own is identified by
        it: a lost read is tried once more, and then fails the setup with its
        own error, before the first poll asks a dead link for everything else.

        Kept off every published document -- a diagnosis carries only its
        stand-in, and diagnostics redact `serial_number`.
        """
        if self._inverter is None:
            async with self._reading():
                try:
                    self.own_serial = await self.device.async_read_serial()
                except (ModbusConnectionError, ModbusTimeoutError) as err:
                    _LOGGER.debug("%s: serial read lost, retrying: %s", self.name, err)
                    self.own_serial = await self.device.async_read_serial()
            return
        try:
            self.own_serial = await self.device.async_read_serial()
        except (ModbusError, TimeoutError, OSError):
            _LOGGER.debug("%s: the wallbox serial did not read", self.name)

    def _model(self) -> str | None:
        """Name the wallbox from the model register it does answer."""
        model: str | None = self.device.model
        return model


class SungrowEnergyBridgeCoordinator(SungrowTieredCoordinator):
    """Poll an EnergyBridge's meter block at unit 3 behind the inverter's dongle.

    Switch, voltage, frequency and power on the fast tier; identity and the
    counters on the slow one. While the house islands the bridge is dead, so
    every read fails and its entities go unavailable until the grid is back.
    """

    kind = "energybridge"
    fast = ENERGYBRIDGE_FAST
    slow = ENERGYBRIDGE_SLOW

    #: Firings to let pass after one the bridge did not answer. An outage
    #: lasts hours, and a dead unit behind a dongle can cost a timeout per
    #: read on the link the inverter's own polls share -- exactly while the
    #: owner is watching the island. Six on the 10-second tier asks about
    #: once a minute, about as soon as the bridge is back with the grid.
    QUIET_FIRINGS = 6

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        """Initialize the coordinator, answering from the start."""
        super().__init__(*args, **kwargs)
        self._quiet = 0
        self._quiet_error: UpdateFailed | None = None

    async def _async_update_data(self) -> UpdateReport:
        """Poll as the tiers say, but not every firing while the bridge is dead."""
        if self._quiet > 0 and self.data is not None:
            self._quiet -= 1
            if self._quiet_error is not None:
                raise self._quiet_error
            kept: UpdateReport = self.data
            return kept
        try:
            report: UpdateReport = await super()._async_update_data()
        except UpdateFailed as err:
            self._quiet, self._quiet_error = self.QUIET_FIRINGS - 1, err
            raise
        dead = all(name in report.failed for name in self.fast)
        self._quiet = self.QUIET_FIRINGS - 1 if dead else 0
        self._quiet_error = None
        self._async_recheck()
        return report

    @property
    def channel_2_counted(self) -> bool:
        """Whether the second channel has counted any energy since energised."""
        counters = self.device.energybridge_counters
        return any(
            bool(value)
            for value in (
                counters.channel_2_forward_energy,
                counters.channel_2_reverse_energy,
            )
        )

    def _grew(self, runtime: SungrowRuntimeData) -> str | None:
        """Name the second channel once it counts: wired since, or missed."""
        if self.channel_2_counted and not runtime.energybridge_channel_2:
            return "its second channel"
        return None

    async def _async_setup(self) -> None:
        """Read the bridge's serial once, for its device page only.

        Masked in every document (`dump.METER_MASKED`); a failed read leaves
        the device without one.
        """
        try:
            self.own_serial = await self.device.async_read_serial()
        except (ModbusError, TimeoutError, OSError):
            _LOGGER.debug("%s: the EnergyBridge serial did not read", self.name)

    def _model(self) -> str | None:
        """Name the bridge from its model text or device code."""
        model: str | None = self.device.model
        return model


@dataclass
class SungrowRuntimeData:
    """Everything a platform needs to build its entities.

    One coordinator per poll tier, so a 5-second reading is not dragged
    along by slow-moving totals. Entities look theirs up by the component
    they read, which is the only thing an entity description knows.
    """

    coordinators: dict[str, SungrowDataUpdateCoordinator]
    """Component attribute name to the coordinator that polls it."""

    capabilities: frozenset[Capability] = frozenset()
    """What this device turned out to have, probed once after the first poll."""

    intervals: dict[str, int] = field(default_factory=dict)
    """Seconds per tier, as configured. A tier missing here is not polled."""

    firmware: tuple[str | None, str | None] = (None, None)
    """The two firmware strings setup read, 2582 and 13250.

    What every firmware-keyed decision of this entry was made from, so a
    poll that reads different ones knows the entry is out of date.
    """

    clock_year: int | None = None
    """The year on the inverter's clock at setup, or None where it did not read.

    Which yearly sensors exist was decided from it (`sensor._year_holds_something`).
    """

    output_type: int | None = None
    """What register 5002 said at setup: single phase, 3P4L or 3P3L.

    `None` where it did not read, which gates nothing.
    """

    inverter_device_id: str | None = None
    """The inverter's device-registry id, which a sub-device hangs off.

    Registered in setup before any platform runs, so it is set whenever an
    entity reads it; `None` only for runtime data built by hand in a test.
    """

    battery: SungrowBatteryCoordinator | None = None
    """The pack's coordinator, when this endpoint has one.

    `None` is the common case and not an error: most installations have no
    Sungrow pack, and a house on a WiNet-S may have one the dongle does not
    forward on this path.
    """

    wallbox: SungrowWallboxCoordinator | None = None
    """The wallbox's coordinator, when this endpoint has one.

    `None` is the common case: most installations have no Sungrow wallbox.
    An inverter entry reads one only behind a WiNet-S on this endpoint, never
    on the inverter's own LAN port; a wallbox with an address of its own is
    an entry of its own, whose runtime data holds it here instead.
    """

    wallbox_elsewhere: str | None = None
    """The serial of the wallbox behind this dongle left to an entry of its own.

    Set when this inverter entry found the wallbox at unit 3 and a wallbox
    entry already reads it at its own address. That entry's removal reloads
    this one, which then reads the wallbox through the dongle again.
    """

    further_packs: tuple[SungrowBatteryCoordinator, ...] = ()
    """Each stack after the first that answered the sweep, a device of its own.

    Parallel SBR or SBH stacks. The inverter's own battery entities already
    cover them all; the first stack's do not.
    """

    energybridge: SungrowEnergyBridgeCoordinator | None = None
    """The EnergyBridge's coordinator, when one answered behind the dongle.

    `None` is the common case, and the whole of every outage that was under
    way when this entry set up: the bridge is dead while the house islands.
    """

    energybridge_channel_2: bool = False
    """Whether the bridge's second channel had counted anything at setup.

    A site with nothing on the second CT reads 0 there, and nothing ever
    removes an entity: its four entities are made only where a counter of its
    own had moved, which it does within minutes of being wired.
    """

    external_sources: tuple[str, ...] = ()
    """Entities reporting generation this inverter cannot see.

    Empty is the common case, and then the two entities in
    `external_descriptions.py` are not created at all -- there is nothing to
    correct for and a correction of zero is a duplicate reading.
    """

    channel_2_generator: bool = False
    """Whether the owner said the meter's channel 2 measures a generator.

    Then it is a source of the corrections beside `external_sources`, read
    from this inverter's own meter (`CONF_METER_CHANNEL_2`).
    """

    @property
    def corrects(self) -> bool:
        """Whether anything is added to the load: the corrections exist."""
        return bool(self.external_sources) or self.channel_2_generator

    legacy_ids: bool = False
    """Whether this entry took over the YAML package's entity ids.

    Read by `serves`, because the answer decides which entities exist and not
    only what they are called: the `legacy_only` sensors are
    created for an entry carrying that history and for nothing else.
    """

    adopted_ids: Mapping[tuple[str, str], str] = field(default_factory=dict)
    """`{(platform, key): id}` of the entities keeping a YAML package's id."""

    diagnosis: Any = None
    """The `DiagnosisRunner` for this entry, or None before setup finishes.

    **After every field callers pass, and it has to be.** Setup and the tests
    build this positionally -- `SungrowRuntimeData(coordinators,
    capabilities, intervals, ...)` -- so a field inserted among the first
    three shifts them silently: `intervals` lands in `capabilities`, and the
    failure is a `KeyError` naming a component, a long way from the cause.

    Typed loosely on purpose: `diagnosis.py` imports this module for the entry
    type, so naming the class here would close the circle. The platforms
    that use it import the real type.
    """

    built_from: Any = None
    """The entry's data and options as setup last read them.

    After `diagnosis`, for the reason `diagnosis` gives. Compared by the update
    listener, so a change setup never reads -- the export limit's measured
    write scale -- does not reload the entry under the entity storing it.
    """

    string_inverter: dict[str, SungrowStringInverterCoordinator] = field(
        default_factory=dict
    )
    """An SG's coordinators by component, where this entry's inverter is one.

    Then `coordinators` is empty: everything keyed on it -- the hybrid's
    entities, capabilities, battery, wallbox, capability test -- has nothing to
    find, which is the gate. After `diagnosis`, for the reason `diagnosis` gives.
    """

    @property
    def is_device_only(self) -> bool:
        """Whether this entry is a device of its own, no inverter of the hybrid's kind.

        An iHomeManager's or Logger's at unit 247, or a microinverter's: its
        diagnosis, and the readings of all but a Logger.
        """
        return self.device is not None

    @property
    def diagnosis_device(self) -> tuple[str, dr.DeviceInfo]:
        """Return the unique-id prefix and device the diagnosis entities sit on.

        The inverter's, the wallbox's own where the entry is a wallbox, or the
        unit 247 device's.
        """
        if self.device is not None:
            prefix, info = self.device
            return prefix, info
        if self.is_wallbox_only:
            assert self.wallbox is not None
            return self.wallbox.inverter_serial, self.wallbox.device_info
        coordinator = self.inverter_coordinator
        serial = coordinator.device.serial_number
        assert serial is not None
        return serial, coordinator.device_info

    @property
    def is_wallbox_only(self) -> bool:
        """Whether this entry is a wallbox at its own address and nothing else."""
        return (
            self.wallbox is not None
            and not self.coordinators
            and not self.string_inverter
        )

    @property
    def is_string_inverter(self) -> bool:
        """Whether this entry's inverter is an SG."""
        return bool(self.string_inverter)

    @property
    def limits_sg_power(self) -> bool:
        """Whether this SG's power limit is a control here, not a sensor.

        Where a write was watched on its firmware, and the block answered.
        """
        if "sg_power_limit" not in self.string_inverter:
            return False
        device = self.inverter_coordinator.device
        return bool(device.limits_power and device.serves("power_limitation_setting"))

    @property
    def inverter_coordinator(self) -> InverterCoordinator[Any]:
        """Return a coordinator of the entry's own inverter, whichever kind.

        For what both kinds answer alike: the serial, the model, the device
        registry entry, raw reads for a diagnosis.
        """
        polled: dict[str, Any] = self.coordinators or self.string_inverter
        first: InverterCoordinator[Any] = next(iter(polled.values()))
        return first

    def coordinator_for(self, component: str) -> SungrowDataUpdateCoordinator:
        """Return the coordinator that owns a component's data."""
        return self.coordinators[component]

    device: Any = None
    """`(unique-id prefix, DeviceInfo)` of an entry that is its own device.

    An iHomeManager, a Logger or a microinverter.

    `None` on every other entry. After `diagnosis`, for the reason it gives.
    """

    ihomemanager: dict[str, Any] = field(default_factory=dict)
    """An iHomeManager entry's coordinators, by component.

    Empty on every other entry, a Logger's included: a Logger shows its
    diagnosis only. After `diagnosis`, for the reason it gives.
    """

    micro_inverter: dict[str, Any] = field(default_factory=dict)
    """A microinverter entry's coordinators, by component; empty on every other.

    After `diagnosis`, for the reason it gives.
    """

    polling_paused: bool = False
    """True while a diagnosis or capability test wants the link to itself.

    After `diagnosis`, for the reason it gives.

    Read by every coordinator on this entry before it polls. Everything here
    shares one serialized connection, so a diagnosis taken while the tiers keep
    firing is a diagnosis taken under contention, and the document says whether
    the coordinators were paused.

    Paused at the *poll* rather than by clearing `update_interval`, which
    would need a private Home Assistant call to cancel the timer already
    scheduled. A coordinator that wakes while this is set returns what it last
    had and touches no register, so entities hold their values instead of going
    unavailable for the length of a run.
    """

    write_owners: list[Any] = field(default_factory=list)
    """The runs holding this entry's controls, oldest first; empty for none.

    After `diagnosis`, for the reason it gives. `write_owner.WriteOwner`s,
    typed loosely for the same reason `diagnosis` is. While one is here every
    control refuses (`write_owner.refuse_while_test_writes`).
    """

    owner_writes: dict[str, Any] = field(default_factory=dict)
    """When the owner last wrote each component, as UTC datetimes.

    After `diagnosis`, for the reason it gives. Auto repeat waits a while after
    one (`write_owner.owner_quiet_until`).
    """

    held_off: set[str] = field(default_factory=set)
    """The fields a switch wrote off and holds so while the register catches up.

    After `diagnosis`, for the reason it gives. For a control that decides on
    such a field: its register still reads on (`switch.SungrowSwitch`).
    """

    recording: Any = None
    """The entry's `recording.RecordingRunner`, or None before setup finishes.

    After `diagnosis`, for the reason it gives.
    """

    interactive_diagnosis: Any = None
    """The entry's `interactive_diagnosis.InteractiveDiagnosisRunner`, or None.

    None also where its kind has no steps.

    After `diagnosis`, for the reason it gives.
    """

    pauses: int = 0
    """How many runs hold polling off now (`async_paused`).

    After `diagnosis`, for the reason it gives. A count rather than the flag
    alone, because two runs can hold the same entry at once -- a wallbox
    entry's managed test pauses the inverter entry it writes through, beside
    that entry's own diagnosis -- and the first to end must not resume
    polling under the other.
    """

    @asynccontextmanager
    async def async_paused(self) -> AsyncIterator[None]:
        """Hold every coordinator on this entry off the link for the duration.

        Restored in a `finally`, so a diagnosis that raises, times out or is
        cancelled cannot leave an entry that has silently stopped polling --
        which would look exactly like the integration having died. Nested or
        overlapping holds resume polling only when the last of them ends.

        What it does **not** do is interrupt a poll already in flight. There is
        no safe way to, and it does not matter: one more read has already been
        paid for, and everything after it waits.
        """
        self.pauses += 1
        self.polling_paused = True
        _LOGGER.debug("Polling paused: a diagnosis or capability test has the link")
        try:
            yield
        finally:
            self.pauses -= 1
            if not self.pauses:
                self.polling_paused = False
                _LOGGER.debug("Polling resumed")

    @property
    def has_wallbox(self) -> bool:
        """Whether a Sungrow wallbox is coupled to this entry's inverter.

        The inverter's charger access port reads a port
        (`Capability.EV_CHARGER_PORT`, wiki: register-33539), which holds
        where nothing reaches the wallbox from here, an inverter on its LAN
        cable among them. Or this entry reads the wallbox, or found it and
        left it to an entry of its own (`wallbox_elsewhere`) -- both mean it
        answered at unit 3 behind the WiNet-S, which it does only on the
        inverter's RS485-1, the port an inverter manages it on.
        """
        return (
            Capability.EV_CHARGER_PORT in self.capabilities
            or self.wallbox is not None
            or self.wallbox_elsewhere is not None
        )

    def serves(self, description: object) -> bool:
        """Whether this description should exist on this entry.

        Two separate questions, and both are answered here because a platform
        should not have to know either: is the component it reads being
        polled, and does this entity exist in this *mode* at all.
        """
        shown_under = getattr(description, "shown_under", None)
        if (
            getattr(description, "legacy_only", False)
            and not self.legacy_ids
            and (shown_under is None or shown_under not in self.capabilities)
        ):
            return False
        withheld_by = getattr(description, "withheld_by", None)
        if withheld_by is not None and withheld_by in self.capabilities:
            return False
        required = getattr(description, "requires", None)
        if required is not None and required not in self.capabilities:
            return False
        # A wallbox to drive, or none of the wallbox controls. The capability
        # behind them is granted by holding 33541 reading a named mode, and
        # that word reads 161 (PV surplus) at 16.0 A on houses with no wallbox
        # at all (wiki: device-wallbox, "33541 doesn't tell it; 33539 does"),
        # so the block's factory state would otherwise offer somebody four
        # controls for a wallbox they have not got.
        if (
            required
            in (Capability.EV_CHARGER_CONTROL, Capability.EV_CHARGER_WINDOW_CONTROL)
            and not self.has_wallbox
        ):
            return False
        replaced = getattr(description, "replaced_by", None)
        if replaced is not None and replaced in self.capabilities:
            return False
        depends = getattr(description, "depends_on", ())
        # On a 3P3L inverter there is no neutral, and 5019-5021 report line
        # voltages (Sungrow's table: "2: line voltage"), so a "Phase A
        # voltage", and a phase power computed from one, would be a different
        # quantity under the wrong name for good. Not created until a 3P3L
        # diagnosis shows what to create instead.
        if self.output_type == LINE_VOLTAGE_OUTPUT_TYPE and PHASE_VOLTAGES & {
            getattr(description, "field", None),
            *depends,
        }:
            return False
        # A block this firmware never answers is not read, so nothing on it.
        polled = self.coordinators.keys() - skipped_on_firmware(self.firmware)
        if depends:
            return all(self.component_of(f) in polled for f in depends)
        return getattr(description, "component", None) in polled

    def component_of(self, field: str) -> str:
        """Return the component a register field lives in."""
        return FIELD_COMPONENTS[field]

    def fastest_component(self, fields: tuple[str, ...]) -> str:
        """Return the component polled most often among these fields.

        A derived value is written when its coordinator fires, so it follows
        the quickest thing it reads — otherwise it would lag the raw sensors
        it is computed from.
        """
        components = {self.component_of(f) for f in fields}
        return min(components, key=self.interval_of)

    def interval_of(self, component: str) -> int:
        """Return how often a component is polled, as configured."""
        return self.intervals[COMPONENT_TIERS[component]]


type SungrowConfigEntry = ConfigEntry[SungrowRuntimeData]


def diagnostics_only(entry: ConfigEntry[Any]) -> bool:
    """Whether an entry has the diagnosis and nothing else (`MODE_DIAGNOSTICS`).

    No longer offered to a new entry; the ones that have it still load so.
    """
    return bool(entry.data.get(CONF_MODE, MODE_DEVICES) == MODE_DIAGNOSTICS)
