"""What the run checks and reads before it writes anything."""

from __future__ import annotations

import logging

from modbus_connection import ModbusError

from ..battery import LIMIT_FIELDS, ceiling as battery_ceiling, family_of
from ..hybrid_inverter.capabilities import (
    Capability,
    Family,
    family_for,
    with_sungrow_battery,
)
from ..hybrid_inverter.derived import RUNNING_STATES
from .base import refused
from .probes import ENUMERATIONS, FORCED_STARTUP, PROBES, Probe
from .records import SAMPLE_COMPONENTS, STATE_COMPONENTS, Guard, Snapshot
from .restore import RestoreSteps
from .states import is_running
from .thresholds import MIN_PV_W, SNAPSHOT_PAUSE, SOC_MARGIN
from .verdicts import (
    NO_BOUNDS,
    NO_SNAPSHOT,
    NOT_CAPABLE,
    TWO_ANSWERS,
    UNCHECKED,
    UNRESTORABLE,
)

_LOGGER = logging.getLogger(__name__)


class PreflightSteps(RestoreSteps):
    """Detect the transport, decide the guards, and take the snapshot."""

    # -- preflight -----------------------------------------------------------

    def _battery_ceiling(
        self, *, discharging: bool = False, limit_register: bool = False
    ) -> float | None:
        """Return what this battery takes, or gives, by the one shared ladder.

        Not the datasheet for an SBH, though the number entities use it: the
        SH-T it hangs on may refuse a limit over what the BMS allows now (P041,
        1550 W over 1450 W), so a probe or its restore would be refused there.
        """
        capacity = None
        sbh = family_of(self._value("battery_firmware_version")) == "SBH"
        if Capability.SUNGROW_BATTERY in self.capabilities and not sbh:
            capacity = self._value("battery_capacity_high_precision")
        return battery_ceiling(
            configured_w=self.options.configured_battery_w,
            sungrow_capacity_kwh=capacity,
            sungrow_family=family_of(self._value("battery_firmware_version")),
            bms_max_charging_current_a=self._value("bms_max_charging_current"),
            bms_max_discharging_current_a=self._value("bms_max_discharging_current"),
            battery_voltage_v=self._value("battery_voltage"),
            bdc_rated_power_w=self._value("bdc_rated_power"),
            discharging=discharging,
            on_sh_rt=family_for(self._value("sungrow_device_type_code")) is Family.RT,
            limit_register=limit_register,
        )

    def _bounds(self, probe: Probe) -> tuple[float, float] | None:
        """Resolve one control's real bounds, asking the device where it knows.

        The inverter knows its own limits better than a table does, and for the
        export limit it states them outright in registers 5622 and 5623. The
        YAML package read them from there rather than hardcoding them and was
        right to; a hardcoded ceiling is a value that is wrong on some model
        nobody owns yet.
        """
        low = probe.minimum
        high = probe.maximum
        if probe.minimum_field is not None:
            value = self._value(probe.minimum_field)
            if value is None:
                return None
            low = float(value)
        if probe.maximum_field is not None:
            value = self._value(probe.maximum_field)
            if value is None:
                return None
            high = float(value)
        if probe.maximum_from_battery:
            # The forced power is one register for both directions, so it is
            # probed under the charge ceiling.
            ceiling = (
                self._battery_ceiling(
                    discharging=probe.field == "battery_max_discharge_power",
                    limit_register=True,
                )
                if probe.field in LIMIT_FIELDS
                else self.snapshot.battery_ceiling
            )
            if ceiling is None:
                return None
            high = float(ceiling)
        if high <= low:
            return None
        return low, high

    def _guards(self) -> None:
        """Refuse a run the house is in no state for.

        In Home Assistant this list is the only protection a button press has,
        because a button has no confirmation dialog. So every refusal is worded
        as the whole explanation rather than as a code, and every one of them
        is checked *before* the snapshot is spent. Each reads what the
        preflight's refresh answered (`_now`), never the poll before it: a run
        must not be let through on the running state of a minute ago.
        """
        if self.options.forced_startup:
            self._standby_guards()
            return
        state = self._now("running_state_raw")
        if state is None:
            raise Guard(
                "The inverter did not report a running state, so this run cannot "
                "tell whether it is safe to write to it.",
                code=1,
            )
        if not is_running(int(state)):
            label = RUNNING_STATES.get(
                int(state), f"an unknown code, 0x{int(state):04X}"
            )
            raise Guard(
                f"The inverter reports {label!r} rather than running. Every "
                "measurement here is about what it does while it works, so start "
                "it and try again."
            )
        pv = self._pv_now()
        self.conditions["pv_w"] = pv
        # A restart alone writes no control and needs no sun: its generating
        # time is simply not measured in the dark.
        dark_is_fine = self.options.allow_dark or self.options.restart_only
        if not dark_is_fine and (pv is None or pv < MIN_PV_W):
            # A PV power that did not read is no 0 W, and is not said to be.
            raise Guard(
                (
                    "The PV power did not read"
                    if pv is None
                    else f"Only {pv:.0f} W of PV"
                )
                + ". The behavioural half of this test measures what the inverter "
                "does with the sun it has, so run it while it is generating, or "
                "ask for the readback half alone."
            )
        soc = self._now("battery_level")
        self.conditions["soc_percent"] = soc
        if Capability.BATTERY in self.capabilities and soc is None:
            raise Guard(
                "This inverter has a battery but did not report its state of "
                "charge, and every battery guard here is computed from it."
            )

    def _standby_guards(self) -> None:
        """Refuse the forced startup check anywhere but low-SoC standby.

        The register does one thing -- wake an inverter that went to sleep
        because the battery reached its minimum with no PV -- so a run in any
        other state would watch nothing, and one with PV would watch the sun
        wake it. Grid-connected only, by the specification; an off-grid
        inverter reports a running state of its own and is refused here.
        """
        if Capability.FORCED_STARTUP not in self.capabilities:
            raise Guard(
                "This inverter does not answer register 13017, so it has no "
                "forced startup to test."
            )
        state = self._now("running_state_raw")
        label = None if state is None else RUNNING_STATES.get(int(state))
        if label is None or label.lower() != "standby":
            shown = label or ("no state" if state is None else f"0x{int(state):04X}")
            raise Guard(
                f"The inverter reports {shown!r} rather than standby. Forced "
                "startup wakes an inverter waiting in standby with its battery "
                "at the minimum and no PV, so run it then -- usually at night "
                "with an empty battery."
            )
        soc = self._now("battery_level")
        minimum = self._now("battery_min_soc")
        self.conditions["soc_percent"] = soc
        if soc is None or minimum is None:
            raise Guard(
                "The battery's state of charge or its minimum did not read, and "
                "low-SoC standby is decided from the two."
            )
        if float(soc) > float(minimum) + SOC_MARGIN:
            raise Guard(
                f"The battery is at {float(soc):.0f} %, above its "
                f"{float(minimum):.0f} % minimum, so this standby is not the "
                "low-SoC one register 13017 is for."
            )
        pv = self._pv_now()
        self.conditions["pv_w"] = pv
        if pv is not None and pv >= MIN_PV_W:
            raise Guard(
                f"{pv:.0f} W of PV: the sun would wake the inverter by itself, so "
                "a start could not be put down to the register."
            )

    async def _leave_out_unrestorable(self) -> None:
        """Leave out a control whose own value the device would not take back.

        A value outside the control's bounds is one some other path put there
        -- an app, an older firmware -- and a run that writes over it can find
        its restore refused: exit 5, a house left changed, and a repair whose
        fix fails the same way. So that value is written back to itself first,
        which changes nothing either way, and a control that refuses it is
        never written. Through a dongle the answer cannot be trusted, so an
        out-of-bounds control is left out there without asking.
        """
        if self.options.dry_run:
            return
        kept: list[Probe] = []
        for probe in self.plan:
            low, high = self.snapshot.bounds[probe.field]
            value = float(self.snapshot.values[probe.field])
            if low <= value <= high:
                kept.append(probe)
                continue
            why = await self._refuses_its_own(probe, value, low, high)
            if why is None:
                kept.append(probe)
                continue
            self.unrestorable[probe.field] = why
            self._note(f"{probe.field}: {UNRESTORABLE} ({why})")
            self._worst(3)
        self.plan = tuple(kept)

    async def _refuses_its_own(
        self, probe: Probe, value: float, low: float, high: float
    ) -> str | None:
        """Write a control's own word back to it; say why not, or None if it took it."""
        held = (
            f"the house holds {value:g} {probe.unit}, outside {low:g}-{high:g} "
            f"{probe.unit}"
        )
        if self.direct is not True:
            return f"{held}, and through a dongle a write of it cannot be checked"
        resolved = self.inverter.component(probe.component).resolved_fields.get(
            probe.field
        )
        word = self.snapshot.raw.get(probe.field)
        if resolved is None or resolved.count != 1 or word is None:
            return f"{held}, and it is not one register word to write back"
        # Touched like every other write: its own word moves nothing, except
        # into 13074, whose firmware may multiply it (`Snapshot.moved`).
        await self._touch(probe.field, int(word))
        try:
            await self.inverter.async_write_word(resolved.address, int(word))
        except (ModbusError, TimeoutError, OSError) as err:
            answer = "refused" if refused(err) else "lost"
            return (
                f"{held}, and writing it back to itself was {answer}: "
                f"{type(err).__name__}: {err}"
            )
        return None

    async def _snapshot_read(
        self, probe: Probe
    ) -> tuple[float | int | None, int | None]:
        """Read one control's current value and raw word, retrying the read.

        Retried because a control that cannot be read here is struck off the
        plan for the *whole run*, and on an inverter something else is polling
        one read can simply drop while the next answers perfectly. A dropped
        read on a contended link is a moment, not a state.
        """
        for attempt in (1, 2, 3):
            await self._refresh(probe.component)
            # Not `_value`: after a lost refresh that is the poll before, and
            # it would be stored beside a word read now.
            value = self._now(probe.field)
            raw = await self._raw(probe)
            if value is not None and raw is not None:
                return value, raw
            if attempt < 3:
                await self.clock.sleep(SNAPSHOT_PAUSE)
        _LOGGER.debug("capability test: %s would not read before the run", probe.field)
        return None, None

    async def _agreed_word(self, probe: Probe, value: float, raw: int) -> int | None:
        """Return the word a dongle's three reads of one control agree on, or None.

        The word alone, the word inside the dump's block, and the value from
        the component's own block, each starting on another register. The
        restore writes the word and falls back on the value, and a word the
        dongle made up would stay in the house. Where the block never answered
        the control is left out too: the other two can start on registers the
        dongle answers itself, and agree on one made-up word.

        **One disagreement is settled, and only through a dongle the transport
        check named** (`direct` False): the lone read 0, and the dump's block
        and the neighbours' read agreeing on another word. A read starting on
        the register gets the dongle's copy, and at gerd and bar12 (WiNet-S)
        the cable held the block's word at every register where the two
        differed, every lone read there 0 or stale; an MG6RL's WiNet-S2 read
        33208 as 85 in a block and 0 alone (#786, 2027-01-01). So the block's
        word is the snapshot's, recorded in `Snapshot.from_block` and
        `conditions["words_from_block"]`, and the restore confirms it by the
        blocks, never alone (`_block_holds`). A non-zero lone read, block and
        neighbours apart, or a transport not known to be a dongle stays two
        answers (the maintainer's decision of 2027-01-01, T-357 (WiNet-S2
        forced-charging read)).
        """
        seen = [f"{raw} read alone"]
        resolved = self.inverter.component(probe.component).resolved_fields[probe.field]
        agree = resolved.field.decode([raw]) == value
        if not agree:
            seen.append(f"{value:g} {probe.unit}".strip() + " with its neighbours")
        block = await self._block_word(probe)
        if block is None:
            seen.append("no answer in a block")
        elif block != raw:
            agree = False
            seen.append(f"{block} in a block")
        if agree and block is not None:
            return raw
        if (
            self.direct is False
            and raw == 0
            and block is not None
            and block != 0
            and resolved.field.decode([block]) == value
        ):
            self.snapshot.from_block.append(probe.field)
            taken = self.conditions.setdefault("words_from_block", {})
            taken[probe.field] = {"alone": raw, "block": block}
            _LOGGER.debug(
                "capability test: %s read %s alone and %s in a block and with its "
                "neighbours; the block's word is the snapshot's",
                probe.field,
                raw,
                block,
            )
            return block
        why = UNCHECKED if agree else TWO_ANSWERS
        self.snapshot.unreadable[probe.field] = why
        self._note(f"{probe.field}: {why} ({', '.join(seen)}), so it was never written")
        self._worst(3)
        return None

    def _safe_soc_probe(self, probe: Probe, value: float) -> bool:
        """Whether a state-of-charge probe stays below where the battery sits.

        The one guard with a bill attached. A minimum state of charge raised
        above the level the battery is actually at is an instruction to charge,
        and a hybrid permitted to charge from the grid will do exactly that --
        with real money, and on some firmware it keeps going past the restore
        until it reaches the setting.
        """
        if probe.field not in ("battery_min_soc", "battery_reserved_soc_for_backup"):
            return True
        soc = self.conditions.get("soc_percent")
        if soc is None:
            return False
        return value < float(soc) - SOC_MARGIN

    async def _preflight(self) -> None:
        """Read everything, resolve the plan, and persist the before-state."""
        self._step("reading the inverter")
        names = (*STATE_COMPONENTS, *SAMPLE_COMPONENTS)
        await self._refresh(*names)
        # The guards below decide whether anything may be written, on what
        # these read *now* (`_now`): a lost read is asked again, as
        # `_snapshot_read` does, before it counts as nothing read.
        for _ in range(2):
            lost = sorted(self._unanswered.intersection(names))
            if not lost:
                break
            await self.clock.sleep(SNAPSHOT_PAUSE)
            await self._refresh(*lost)
        self.capabilities = with_sungrow_battery(
            self.inverter.capabilities(),
            pack_found=self._sungrow_pack,
            capacity_kwh=self._value("battery_capacity_high_precision"),
            battery_firmware=self._value("battery_firmware_version"),
        )
        self.direct = await self._detect_transport()
        self._transport_checked = True
        self.conditions["direct_connection"] = self.direct
        if self.direct is False:
            self._note(
                "this endpoint is a WiNet-S rather than the inverter's own "
                "port, and a WiNet-S answers a register stale after "
                "forwarding a write to it -- so every readback verdict here "
                "describes what the dongle reported, not what the register "
                "holds. Waiting does not help: polled every 5 s for two "
                "minutes one never reported a value the cable had confirmed. "
                "The behavioural checks are unaffected. A control is written "
                "only where separate reads of it agreed before the run, or where "
                "it read 0 alone and its block and neighbours agreed on another "
                "word, which is then the one put back; the restore puts back "
                "only what this run wrote, and reads back only such a word, in "
                "its blocks"
            )
        elif self.direct is None:
            self._note(
                "the transport could not be settled: register 6100 was "
                "neither answered nor refused in "
                f"{self.TRANSPORT_ATTEMPTS} attempts -- the reads failed on "
                "the link itself, which is what contention looks like from "
                "this end. A cable answers that register and a dongle "
                "refuses it, but a lost read says neither. So the readback "
                "table below is reported as measured and carries whatever "
                "weight an unknown transport deserves: if this endpoint is "
                "in fact a dongle, those verdicts describe its cache rather "
                "than the register. The behavioural checks are unaffected"
            )
        self.conditions["capabilities"] = sorted(
            capability.value for capability in self.capabilities
        )
        self.conditions["model"] = self.inverter.model
        self._guards()

        snapshot = Snapshot(taken_at=self.clock.monotonic(), touched=[], moved=[])
        snapshot.battery_ceiling = self._battery_ceiling()
        snapshot.battery_discharge_ceiling = self._battery_ceiling(discharging=True)
        self.snapshot = snapshot
        self.conditions["battery_ceiling_w"] = snapshot.battery_ceiling
        self.conditions["battery_discharge_ceiling_w"] = (
            snapshot.battery_discharge_ceiling
        )

        plan: list[Probe] = []
        candidates: tuple[Probe, ...] = (*PROBES, *ENUMERATIONS)
        if self.options.forced_startup:
            candidates = (FORCED_STARTUP,)
        for probe in candidates:
            if probe.leave is not None and not getattr(self.options, probe.leave):
                continue
            if probe.requires is not None and probe.requires not in self.capabilities:
                self._note(
                    f"{probe.field}: {NOT_CAPABLE} "
                    f"({probe.requires.value} did not answer)"
                )
                continue
            value, raw = await self._snapshot_read(probe)
            if value is None or raw is None:
                snapshot.unreadable[probe.field] = NO_SNAPSHOT
                self._note(f"{probe.field}: {NO_SNAPSHOT}, so it was never written")
                self._worst(3)
                continue
            if self.direct is not True:
                agreed = await self._agreed_word(probe, value, raw)
                if agreed is None:
                    continue
                raw = agreed
            snapshot.values[probe.field] = value
            snapshot.raw[probe.field] = raw
            if probe in ENUMERATIONS:
                continue
            bounds = self._bounds(probe)
            if bounds is None:
                self._note(f"{probe.field}: {NO_BOUNDS}")
                self._worst(3)
                continue
            snapshot.bounds[probe.field] = list(bounds)
            plan.append(probe)
        self.plan = tuple(plan)

        if self._on_snapshot is not None:
            # Before the first write, and the caller is expected to flush. A
            # snapshot that reaches the disk after the first write describes a
            # house that has already been changed.
            await self._on_snapshot(snapshot)
        self._step("the before-state is saved")
        await self._leave_out_unrestorable()
