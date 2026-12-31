"""Leg C: what the inverter does with what was written."""

from __future__ import annotations

import logging

from ..hybrid_inverter.capabilities import Capability
from .effects_clock import ClockEffect
from .effects_grid import GridSteps
from .effects_modes import ModeSteps
from .effects_scan import ScanSteps
from .effects_schedules import ScheduleSteps
from .probes import (
    EMS_FORCED,
    EMS_MODE,
    FORCE_CHARGE,
    FORCE_DISCHARGE,
    FORCED_CMD,
    PV_CUT,
    Probe,
)
from .records import EffectResult
from .thresholds import (
    CEILING_RECOVERY,
    DISCHARGE_SOC_FLOOR,
    EFFECT_FLOOR_W,
    PV_CUT_MIN_W,
    PV_CUT_ON,
    PV_CUT_SETTLE,
    PV_RECOVERY,
    SOC_CEILING_FLOOR,
    SOC_CEILING_MARGIN,
    SOC_CHARGE_CEILING,
    SOC_MARGIN,
    STOPPED_W,
)
from .verdicts import UNCURABLE

_LOGGER = logging.getLogger(__name__)


class EffectSteps(ClockEffect, ScanSteps, ScheduleSteps, GridSteps, ModeSteps):
    """Watch the inverter's power answer a write, while the sun is up."""

    async def _effects(self) -> list[EffectResult]:
        """Run the behavioural checks the house is actually in a state for."""
        results: list[EffectResult] = []
        if self.options.simulated:
            # Not a shortcut to save time, though it does. A simulator stores
            # raw words and computes no power flows, so every window would read
            # the same seeded number before, during and after -- which this
            # phase would correctly report as "nothing measurable happened", a
            # verdict that says something about the simulator and nothing about
            # any inverter. Skipping it is the honest answer; running it would
            # fill a report with rows that look like evidence.
            self._note(
                "no behavioural checks: a simulator has no power flows to change, "
                "so there was nothing for a setting to have an effect on"
            )
            return results
        if Capability.BATTERY in self.capabilities:
            results.extend(await self._forced_effects())
            results.extend(await self._soc_ceiling_effect())
        else:
            # A cluster slave without one answers 0 % for its level, which
            # reads as room to charge: a window written there starts nothing,
            # and "no effect" would be held against the firmware.
            self._note(f"no battery check: this inverter has none, {UNCURABLE}")
        results.extend(await self._export_effect())
        results.extend(await self._pv_cut_effect())
        results.extend(await self._global_mpp_scan_effect())
        if Capability.BATTERY in self.capabilities:
            results.extend(await self._charge_window_effect())
            results.extend(await self._discharge_window_effect())
            results.extend(await self._start_power_effects())
            results.extend(await self._import_limit_effect())
            results.extend(await self._ems_heartbeat_effect())
        results.extend(await self._clock_effect())
        if self._expired("effect"):
            self._worst(3)
            self._note("the behavioural phase ran out of time before every check ran")
        return results

    async def _forced_effects(self) -> list[EffectResult]:
        """Command a charge and a discharge, where the battery has room for them."""
        results: list[EffectResult] = []
        soc = self.conditions.get("soc_percent")
        power = self._forced_power()

        skip_charge = self._skips("forced charge")
        skip_discharge = self._skips("forced discharge")
        if skip_charge and skip_discharge:
            pass
        elif power is None:
            self._note(
                "no behavioural check of the battery: its forced charge power could "
                "not be resolved, so nothing could be commanded"
            )
        else:
            charge = (
                None
                if skip_charge
                else self._under_cap("battery_max_charge_power", power, "charge")
            )
            if charge is None:
                pass
            elif soc is not None and float(soc) < SOC_CHARGE_CEILING:
                if not self._expired("effect"):
                    self._step(f"forced charge at {charge:g} W")
                    results.append(
                        await self._bracket(
                            "forced charge",
                            self._charging,
                            "battery charge power",
                            charge,
                            lambda: self._forced(FORCE_CHARGE, charge),
                            self._unforce,
                            setpoint=True,
                            holds=((EMS_MODE, EMS_FORCED), (FORCED_CMD, FORCE_CHARGE)),
                        )
                    )
            else:
                self._note(
                    "no forced charge check: the battery is too full for a charge "
                    "to measure the setting rather than the pack's own taper"
                )
            floor = self._discharge_floor()
            discharge = (
                None
                if skip_discharge
                else self._under_cap("battery_max_discharge_power", power, "discharge")
            )
            if discharge is None:
                pass
            elif (no_room := self._no_room_for(discharge)) is not None:
                self._note(no_room)
            elif soc is not None and float(soc) > max(
                floor + SOC_MARGIN, DISCHARGE_SOC_FLOOR
            ):
                if not self._expired("effect"):
                    self._step(f"forced discharge at {discharge:g} W")
                    results.append(
                        await self._bracket(
                            "forced discharge",
                            self._discharging,
                            "battery discharge power",
                            discharge,
                            lambda: self._forced(FORCE_DISCHARGE, discharge),
                            self._unforce,
                            setpoint=True,
                            holds=(
                                (EMS_MODE, EMS_FORCED),
                                (FORCED_CMD, FORCE_DISCHARGE),
                            ),
                        )
                    )
            else:
                self._note(
                    "no forced discharge check: the battery is at or near its "
                    f"{floor:g} % floor (its minimum state of charge, or the "
                    "backup reserve with backup mode on), or under "
                    f"{DISCHARGE_SOC_FLOOR:g} % where a pack keeps its own, so "
                    "there is nothing to discharge"
                )
        return results

    def _no_room_for(self, discharge: float) -> str | None:
        """Say why the AC side leaves a forced discharge no room, or None.

        bigz2012's SH10RS on P073 gave 174.5 W of a 1250 W discharge with
        9814 W of PV on its 10 kW rating (5001), where the same machine gave
        1256 W with 3.5 kW of PV: the inverter's output was full, and what it
        held back was judged a decade off. Without room for the command, the
        check measures the rating, not the setting.
        """
        pv = self.conditions.get("pv_w")
        rated = self._value("inverter_rated_output")
        if pv is None or not rated or float(pv) + discharge <= float(rated):
            return None
        return (
            f"no forced discharge check: {float(pv):.0f} W of PV leaves the "
            f"inverter's {float(rated):.0f} W rating no room for {discharge:g} W "
            "from the battery, so the check would measure the rating"
        )

    async def _soc_ceiling_effect(self) -> list[EffectResult]:
        """Lower the charge ceiling under the battery and watch the charge stop.

        The only safe behavioural test of a state-of-charge limit, and the
        reason is the direction: it **stops** a charge rather than commanding
        one. The mirror-image test on `battery_min_soc` -- raise the floor above
        where the battery sits -- is an instruction to buy electricity, which is
        why the guards refuse it and why it is not written.

        What it establishes that a readback cannot: that this register is a
        ceiling the inverter actually enforces, not merely a number it stores.
        A scale error here is invisible to leg C in either direction, though --
        95 % and 9.5 % are both below a charging battery, so both would stop the
        charge. That is leg B's to catch, and the report says so rather than
        letting a `CONFIRMED` here be read as more than it is.

        Preconditions, all of which self-skip: the battery must be charging
        (nothing to stop otherwise), the state of charge must leave room above
        the register's own 50 % floor, and `battery_max_soc` must be in the plan.
        """
        if self._skips("charge ceiling"):
            return []
        probe = next((row for row in self.plan if row.field == "battery_max_soc"), None)
        if probe is None:
            return []
        soc = self.conditions.get("soc_percent")
        if soc is None or float(soc) < SOC_CEILING_FLOOR:
            self._note(
                "no charge-ceiling check: the battery is too low for the ceiling "
                f"to be put under it, since {probe.field} cannot go below "
                f"{probe.minimum:g} %"
            )
            return []
        sample = await self._one_sample()
        charging = self._charging(sample) or 0.0
        if charging < STOPPED_W:
            self._note(
                f"no charge-ceiling check: the battery was not charging "
                f"({charging:.0f} W), so there was no charge to stop"
            )
            return []
        if self._expired("effect"):
            return []

        original = self.snapshot.values.get(probe.field)
        target = float(soc) - SOC_CEILING_MARGIN
        low, high = self.snapshot.bounds[probe.field]
        target = min(max(target, low), high)
        self._step(f"charge ceiling at {target:g} %")

        async def apply() -> str | None:
            return await self._write(probe, target)

        async def undo() -> None:
            if original is not None:
                await self._write(probe, float(original))

        return [
            await self._bracket(
                "charge ceiling",
                self._charging,
                "battery charge power",
                target,
                apply,
                undo,
                # The one check whose commanded value is not a power. Without
                # this a state of charge prints as "62.4 W" in a table full of
                # real watts, where nothing about it looks wrong.
                commanded_unit="%",
                setpoint=False,
                expect_stop=True,
                resumes_within=CEILING_RECOVERY,
            )
        ]

    async def _pv_cut_effect(self) -> list[EffectResult]:
        """Cut PV through register 31211 and watch DC power go to zero.

        The check `capabilities.CONFIRMED_ON_FIRMWARE` is seeded from. Leg C
        alone, and nothing weaker would do: the register is outside the
        specification, so there is no scale for leg B to check, and a readback
        proves only that a word was stored -- through a dongle not even that.
        What matters is whether the inverter stops generating.

        Like the charge ceiling it stops something rather than starting it,
        and it is undone by the snapshot's own word, not by an assumed
        "allowed". Needs leave (`Options.cut_pv`), the register, and enough
        PV for a stop to be told from a cloud.
        """
        if self._skips("PV generation cut"):
            return []
        original = self.snapshot.values.get(PV_CUT.field)
        if original is None:
            # Not capable, or not readable: preflight has already said which.
            return []
        if not self.options.cut_pv:
            self._note(
                "no PV cut check: this run was not given leave to cut PV "
                "generation, so register 31211 was read and never written"
            )
            return []
        sample = await self._one_sample()
        pv = sample.pv or 0.0
        if pv < PV_CUT_MIN_W:
            self._note(
                f"no PV cut check: PV was {pv:.0f} W, under the {PV_CUT_MIN_W:.0f} W "
                "a stop needs to be told from the sky"
            )
            return []
        if self._expired("effect"):
            return []
        self._step("PV generation cut")

        async def apply() -> str | None:
            return await self._write(PV_CUT, PV_CUT_ON)

        async def undo() -> None:
            await self._write(PV_CUT, float(original))

        result = await self._bracket(
            "PV generation cut",
            self._pv,
            "total DC power",
            None,
            apply,
            undo,
            setpoint=False,
            expect_stop=True,
            settle=PV_CUT_SETTLE,
            recovery=PV_RECOVERY,
        )
        if (
            result.after is not None
            and result.before is not None
            and result.before >= PV_CUT_MIN_W
            and result.after < STOPPED_W
        ):
            self._worst(3)
            self._note(
                f"PV generation cut: PV was still at {result.after:.0f} W "
                f"{PV_RECOVERY:.0f} s after register 31211 was put back, so the "
                "recovery is slower than measured elsewhere or did not happen"
            )
        return [result]

    async def _start_power_effects(self) -> list[EffectResult]:
        """Raise a start threshold above the flow it gates, and watch it stop.

        33149 and 33150 hold the surplus a battery needs before it starts
        charging, and the deficit before it starts discharging. With the
        battery moving a few hundred watts, a threshold at its maximum above
        that flow should hold the battery still; a battery that carries on
        says the threshold gates a start, not a flow already running, which
        is recorded as such. Judged as a stop, bracketed like the discharge
        windows'.
        """
        results: list[EffectResult] = []
        for check, skip, field, flow, label, other in (
            (
                "charging start threshold",
                "no charging threshold check",
                "battery_charging_start_power",
                self._charging,
                "battery charge power",
                self._exporting,
            ),
            (
                "discharging start threshold",
                "no discharging threshold check",
                "battery_discharging_start_power",
                self._discharging,
                "battery discharge power",
                self._importing,
            ),
        ):
            if self._skips(check):
                continue
            probe = next((row for row in self.plan if row.field == field), None)
            if probe is None:
                continue
            high = float(self.snapshot.bounds[field][1])
            sample = await self._one_sample()
            moving = flow(sample) or 0.0
            spill = other(sample) or 0.0
            if (
                not STOPPED_W <= moving <= high - EFFECT_FLOOR_W
                or spill >= EFFECT_FLOOR_W
            ):
                self._note(
                    f"{skip}: {label} was {moving:.0f} W with "
                    f"{spill:.0f} W past the battery; it needs {STOPPED_W:.0f} to "
                    f"{high - EFFECT_FLOOR_W:.0f} W, all of it through the battery"
                )
                continue
            if self._expired("effect"):
                break
            self._step(check)
            original = self.snapshot.raw[field]

            async def apply(probe: Probe = probe, high: float = high) -> str | None:
                return await self._write(probe, high)

            async def undo(probe: Probe = probe, original: int = original) -> None:
                await self._write_word(probe, original)

            results.append(
                await self._bracket(
                    check,
                    flow,
                    label,
                    high,
                    apply,
                    undo,
                    setpoint=False,
                    expect_stop=True,
                )
            )
        return results
