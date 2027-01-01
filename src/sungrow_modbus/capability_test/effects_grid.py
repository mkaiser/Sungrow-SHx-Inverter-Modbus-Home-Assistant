"""Leg C at the meter: the site import limit and the export limit."""

from __future__ import annotations

import logging
import math

from ..hybrid_inverter.capabilities import Capability
from .choosing import export_cap, pv_export
from .coverage import (
    EXPORT_DISCHARGE,
    EXPORT_PV,
    MADE_BY_DISCHARGING,
    NO_DISCHARGE_CHECK,
    NO_PV_CHECK,
)
from .effects_bracket import BracketSteps
from .probes import (
    EMS_MODE,
    EXPORT_MODE,
    FORCE_CHARGE,
    FORCE_DISCHARGE,
    FORCED_CMD,
    IMPORT_LIMIT,
    MODE_ON,
)
from .records import EffectResult, Sample
from .thresholds import (
    DISCHARGE_SOC_FLOOR,
    EFFECT_FLOOR_W,
    FORCE_EXPORT_HEADROOM,
    FORCE_EXPORT_MARGIN,
    IMPORT_LIMIT_MIN_W,
    IMPORT_LIMIT_PROBE_WORDS,
    MIN_EXPORT_W,
    SETTLE,
    SOC_CHARGE_CEILING,
    SOC_MARGIN,
)
from .verdicts import REFUSED, median

_LOGGER = logging.getLogger(__name__)


class GridSteps(BracketSteps):
    """Cap what crosses the meter, and watch it come down to the cap."""

    # -- the site import limit ----------------------------------------------

    async def _import_limit_effect(self) -> list[EffectResult]:
        """Cap grid import under a forced charge and watch import meet the cap.

        Register 32998 is outside Sungrow's document (discussion #546), so
        this is the write that would let the integration offer it as a
        control. A forced charge makes the house import; a cap halfway
        between that import and what the house imports with no charge at all
        (load less PV) is one the inverter can only meet by cutting the
        charge, which is what it did on the maintainer's SH10RT (P020). Judged
        as a cap: import during, against the cap commanded, bracketed by the
        house under the same forced charge before and after. A decade off is
        a wrong scale, the finding a slider would otherwise ship with.

        Then, with the charge stopped, the words around the register's range
        (`IMPORT_LIMIT_PROBE_WORDS`) once each, to record which the device
        refuses. Every write is followed by the snapshot's word, and the
        ordinary restore puts it back again. Needs leave
        (`Options.import_limit`), a battery with room to charge, and the
        forced charge power.
        """
        if self._skips("site import limit"):
            return []
        if not self.options.import_limit:
            return []
        if not self._snapshotted((IMPORT_LIMIT,)):
            self._note(
                "no import limit check: register 32998 did not answer or could "
                "not be read before the run"
            )
            return []
        original = self.snapshot.raw[IMPORT_LIMIT.field]
        if original == 0:
            # A dongle's 0 for a register it does not forward is no limit,
            # and 0 is not a word the device takes (`IMPORT_LIMIT_PROBE_WORDS`).
            self._note(
                "no import limit check: register 32998 read 0, which is not a "
                "limit the inverter takes"
            )
            return []
        power = self._forced_power()
        if power is None:
            self._note(
                "no import limit check: the forced charge power could not be "
                "resolved, so no charge could be commanded to cap"
            )
            return []
        charge = self._under_cap("battery_max_charge_power", power, "charge")
        if charge is None:
            return []
        soc = self.conditions.get("soc_percent")
        if soc is None or float(soc) >= SOC_CHARGE_CEILING:
            self._note(
                "no import limit check: "
                + (
                    "the battery's state of charge did not read"
                    if soc is None
                    else "the battery is too full for a forced charge to cap"
                )
            )
            return []
        if self._expired("effect"):
            return []
        self._step("site import limit")
        if self.options.dry_run:
            return [
                await self._bracket(
                    "site import limit",
                    self._importing,
                    "grid import power",
                    None,
                    self._nothing,
                    self._nothing_undone,
                    setpoint=False,
                )
            ]
        results: list[EffectResult] = []
        failure = await self._forced(FORCE_CHARGE, charge)
        try:
            if failure is not None:
                self._worst(3)
                self._note(f"no import limit check: the forced charge {failure}")
                return []
            await self._wait(SETTLE)
            if self.stopped:
                return []
            # The cap is sized on, and judged against, the import this charge
            # makes: a charge that did not take leaves the house's own import,
            # and a cap halfway down it would read as "nothing moved".
            taking = self._charging(await self._one_sample())
            accepted = self.accepted_forced_w or charge
            if taking is None or taking < accepted / 2:
                self._worst(3)
                self._note(
                    "no import limit check: the forced charge did not take "
                    + (
                        "(the battery power did not read)"
                        if taking is None
                        else f"({taking:.0f} W of {accepted:.0f} W)"
                    )
                )
                return []
            sizing = await self._window(self._importing)
            cap = None if not sizing else self._import_cap(median(sizing), charge)
            if cap is None:
                return []
            word = round(cap / 1000 / IMPORT_LIMIT.spec_units_per_count)

            async def apply() -> str | None:
                return await self._write(
                    IMPORT_LIMIT, word * IMPORT_LIMIT.spec_units_per_count
                )

            async def undo() -> None:
                await self._write_word(IMPORT_LIMIT, original)

            results.append(
                await self._bracket(
                    "site import limit",
                    self._importing,
                    "grid import power",
                    cap,
                    apply,
                    undo,
                    setpoint=False,
                )
            )
        finally:
            await self._unforce()
        await self._import_limit_words(original)
        return results

    def _import_cap(self, importing: float, charge: float) -> float | None:
        """Return the cap, in W, the check commands, or None with a note.

        Halfway between the import under the forced charge and the import the
        house needs with no charge at all, so a cap obeyed moves import by
        half the charge either way. Rounded down to the register's 10 W.
        """
        accepted = self.accepted_forced_w or charge
        floor = max(0.0, importing - accepted)
        cap = max(IMPORT_LIMIT_MIN_W, floor + (importing - floor) / 2)
        cap = math.floor(cap / 10) * 10
        self.conditions["import_limit_sizing_w"] = round(importing)
        if importing - cap < 2 * EFFECT_FLOOR_W:
            self._worst(3)
            self._note(
                f"no import limit check: the forced charge drew only "
                f"{importing:.0f} W from the grid, too little for a cap under it "
                "to be told from the house moving; PV was covering it, and a run "
                "after dark measures it"
            )
            return None
        return float(cap)

    async def _import_limit_words(self, original: int) -> None:
        """Write each of `IMPORT_LIMIT_PROBE_WORDS` once and record the answer.

        Three answers, in `conditions`: taken, refused with the exception the
        device came back with (0x04 is the device saying the word is out of
        range), or not answered -- a lost link or a timeout, which says
        nothing about the register. Each is followed by the snapshot's word,
        so a 0 that is taken caps import for one write's time. Through a
        WiNet-S a refusal is not proof the word did not land, which the
        report's transport says.
        """
        if self.options.dry_run or self._expired("effect"):
            return
        answers: dict[str, str] = {}
        for word in IMPORT_LIMIT_PROBE_WORDS:
            failure = await self._write_word(IMPORT_LIMIT, word)
            if failure is None:
                answers[str(word)] = "taken"
            else:
                # A busy answer (0x06) is no refusal: `base.refused`.
                said = "refused" if failure == REFUSED else "not answered"
                answers[str(word)] = f"{said}: {self._word_error}"
            await self._write_word(IMPORT_LIMIT, original)
        self.conditions["import_limit_words"] = answers

    async def _force_export(self, sample: Sample) -> float | None:
        """Make the house export by discharging the battery, or say why not.

        The export limit check needs power actually leaving, and most houses
        never offer it: a battery soaks up the surplus while the sun is up, and
        at night there is no surplus. Without this, the register with the one
        firmware quirk this project has found is measurable only on a lucky
        afternoon.

        Discharging is the lever that works whenever the battery has charge,
        including after dark. Commanding more than the house is using sends the
        difference to the grid by definition -- no weather required.

        Returns the power it commanded, or None with a note saying which
        precondition was not met. Note what this costs: a minute of somebody's
        battery through a round trip. Small, but not nothing, which is why it
        is only reached when the house is not exporting on its own.
        """
        if Capability.BATTERY not in self.capabilities:
            self._note(
                "could not make the house export: no battery to discharge, and it "
                "was not exporting on its own"
            )
            return None
        if "battery_forced_charge_discharge_power" in self.unrestorable:
            self._note(
                "could not make the house export: the forced power is left out, "
                "because its own value would not go back"
            )
            return None

        if not self._snapshotted((EMS_MODE, FORCED_CMD)):
            self._note(
                "could not make the house export: the EMS mode or the forced "
                "command could not be read before the run"
            )
            return None

        soc = self.conditions.get("soc_percent")
        floor = self._discharge_floor()
        if soc is None or float(soc) <= max(floor + SOC_MARGIN, DISCHARGE_SOC_FLOOR):
            self._note(
                "could not make the house export: the battery is at "
                f"{soc}% against a floor of {floor:g}%, so there is nothing to "
                "spend on making one"
            )
            return None

        # Enough to cover the house and clear the threshold with room to spare,
        # because load moves while the windows are being taken. Derived from the
        # same figure the verdict uses rather than picked.
        load = abs(sample.load or 0.0)
        # Rounded to a whole watt, and not for tidiness. These registers hold
        # integers, and `NumberField.encode` takes a fast path on a factor-1
        # field -- `raw = int(value)`, which **truncates**. A fractional command
        # would land one count low, fail its own verification, and abandon the
        # discharge with "off by something else".
        want = float(round(load + MIN_EXPORT_W * FORCE_EXPORT_MARGIN))
        ceiling = self.snapshot.battery_discharge_ceiling
        if ceiling is not None:
            # Aim below the ceiling rather than at it. The figure was read at
            # preflight and the pack's real limit drifts underneath it, so
            # asking for the last few per cent is asking to be clamped.
            usable = float(round(ceiling * (1.0 - FORCE_EXPORT_HEADROOM) / 10.0)) * 10
            want = min(want, usable)
        cap = self.snapshot.values.get("battery_max_discharge_power")
        if cap is not None and 0 < float(cap) < want:
            # The house's own discharge limit binds before the pack's does.
            want = float(cap)
            if want - load < MIN_EXPORT_W:
                self._note(
                    "could not make the house export: the house holds "
                    f"battery_max_discharge_power at {want:g} W against a "
                    f"{load:.0f} W house"
                )
                return None
        if want - load < MIN_EXPORT_W:
            self._note(
                f"could not make the house export: {want:.0f} W is the most this "
                f"battery will give against a {load:.0f} W house, which leaves "
                f"{want - load:.0f} W of export where a cap needs "
                f"{MIN_EXPORT_W:.0f} W to bind"
            )
            return None

        self._step(f"discharging {want:g} W to make the house export")
        failure = await self._forced(FORCE_DISCHARGE, want, allow_clamp=True)
        if failure is not None:
            await self._unforce()
            self._note(f"could not make the house export: the discharge {failure}")
            return None
        await self._wait(SETTLE)
        # What the pack accepted, not what was asked for: a clamp is allowed
        # here, so the figure the report quotes has to be the real one.
        return self.accepted_forced_w if self.accepted_forced_w is not None else want

    def _cap_can_bind(
        self, target: float, exporting: float, says: str, *, made: bool = False
    ) -> bool:
        """Whether a cap of `target` lands measurably below `exporting`.

        `EFFECT_FLOOR_W` below it, the same floor a verdict needs, or the check
        could only ever report that nothing happened. Notes why not.
        `says` opens the note; `made` says the export would be manufactured by
        discharging.
        """
        if exporting - target >= EFFECT_FLOOR_W:
            return True
        source = (
            f"a discharge could make about {exporting:.0f} W of export"
            if made
            else f"the house was exporting {exporting:.0f} W"
        )
        self._note(
            f"{says}: the lowest export limit this inverter "
            f"accepts gives a cap of {target:.0f} W, and {source}, so the cap "
            f"could not come {EFFECT_FLOOR_W:.0f} W below it"
        )
        return False

    async def _feed_in_ratio(self) -> float | None:
        """Read register 13088, the feed-in limitation ratio, now; None if lost.

        `_now`, not `_value`: a lost read leaves the poll before in the
        component, which recorded as "during" would be the ratio before.
        """
        await self._refresh("fast_holding")
        value = self._now("feed_in_limitation_ratio")
        return None if value is None else float(value)

    async def _export_effect(self) -> list[EffectResult]:
        """Limit the export, if there is one and limiting is allowed.

        Two checks, one per run: the cap against PV export where the house has
        enough of it, and otherwise against an export the battery is discharged
        for. An inverter can hold one and not the other, so neither answers for
        the other.

        Worth being plain about what this can and cannot show. A cap is only
        observable while the uncapped quantity exceeds it, so a limit read ten
        times too large leaves the export exactly where it was -- which is
        indistinguishable from the write doing nothing, from the mode being off,
        and from a cloud. This check can catch a limit applied a decade too
        *small*; the decade too large is leg B's to find, and only leg B's.
        """
        on_pv = not self._skips(EXPORT_PV)
        # Without a battery there is no such check, so nothing to note either.
        by_discharge = Capability.BATTERY in self.capabilities and not self._skips(
            EXPORT_DISCHARGE
        )
        if not on_pv and not by_discharge:
            return []
        probe = next(
            (row for row in self.plan if row.field == "export_power_limit"), None
        )
        if probe is None:
            return []
        neither = "no export limit check"
        if not by_discharge:
            neither = NO_PV_CHECK
        elif not on_pv:
            neither = NO_DISCHARGE_CHECK
        mode = self.snapshot.values.get(EXPORT_MODE.field)
        if mode is None:
            self._note(
                f"{neither}: feed-in limitation could not be read before the run"
            )
            return []
        if (unsafe := self._export_limit_unsafe()) is not None:
            self._note(f"{neither}: {unsafe}")
            return []
        if mode != MODE_ON and not self.options.enable_export_limit:
            self._note(
                f"{neither}: feed-in limitation is switched off on this "
                "inverter, and this run was not given leave to switch it on"
            )
            return []
        # The cap is known before anything is commanded: the stated effect,
        # clamped to the register's live bounds. Where the lowest limit the
        # inverter accepts is above what the house exports, no cap it would
        # take can bind -- measured on a master whose 13074 minimum is
        # 11880 W, exporting 7.4 kW. Said up front, and before a battery is
        # discharged to manufacture an export the cap would still sit above.
        target = export_cap()
        low, high = self.snapshot.bounds[probe.field]
        target = min(max(target, low), high)
        sample = await self._one_sample()
        exporting = self._exporting(sample) or 0.0
        from_pv = pv_export(exporting, sample.battery) or 0.0
        if from_pv >= MIN_EXPORT_W:
            check = EXPORT_PV
            if by_discharge:
                self._note(
                    f"{NO_DISCHARGE_CHECK}: PV alone was exporting {from_pv:.0f} W, "
                    "so the cap would not be measured on the battery; an hour "
                    "without that surplus can"
                )
            if not on_pv:
                return []
        else:
            check = EXPORT_DISCHARGE
            if on_pv:
                self._note(
                    f"{NO_PV_CHECK}: PV was exporting {max(0.0, from_pv):.0f} W, "
                    f"under the {MIN_EXPORT_W:.0f} W a cap needs to bind "
                    "against; a sunny hour can measure it"
                )
            if not by_discharge:
                return []
        if exporting < MIN_EXPORT_W and not self._cap_can_bind(
            target, MIN_EXPORT_W * FORCE_EXPORT_MARGIN, NO_DISCHARGE_CHECK, made=True
        ):
            return []

        # Not exporting on its own? Make it, rather than skipping. The discharge
        # is held across all three windows deliberately: released between them,
        # the "after" reading would be measuring the discharge stopping rather
        # than the limit being lifted, and the drift gate would fail a check
        # that had worked.
        discharging: float | None = None
        if exporting < MIN_EXPORT_W:
            discharging = await self._force_export(sample)
            if discharging is None:
                return []
            if self.stopped:
                await self._unforce()
                return []
            exporting = self._exporting(await self._one_sample()) or 0.0
            if exporting < MIN_EXPORT_W:
                await self._unforce()
                self._note(
                    f"{NO_DISCHARGE_CHECK}: discharging {discharging:.0f} W still "
                    f"only produced {exporting:.0f} W of export, under the "
                    f"{MIN_EXPORT_W:.0f} W a cap needs to bind against"
                )
                return []

        says = NO_PV_CHECK if check == EXPORT_PV else NO_DISCHARGE_CHECK
        if self._expired("effect") or not self._cap_can_bind(target, exporting, says):
            if discharging is not None:
                await self._unforce()
            return []
        if check == EXPORT_PV:
            self._step(f"export limit on PV at {target:g} W")
        else:
            self._step(f"export limit under a discharge at {target:g} W")

        ratio_before = await self._feed_in_ratio()

        async def apply() -> str | None:
            if (
                mode != MODE_ON
                and (failure := await self._write(EXPORT_MODE, MODE_ON)) is not None
            ):
                return failure
            failure = await self._write(probe, target)
            if failure is None:
                await self.clock.sleep(self.WRITE_SETTLE)
                # Register 13088 beside 13074: whether the inverter states the
                # limit as a ratio of its rating too. Recorded, never judged.
                self.conditions["feed_in_ratio"] = {
                    "before_percent": ratio_before,
                    "during_percent": await self._feed_in_ratio(),
                    "limit_w": target,
                    "rated_w": self._value("inverter_rated_output"),
                }
            return failure

        async def undo() -> None:
            original = self.snapshot.values.get(probe.field)
            if original is not None:
                await self._write(probe, float(original))
            if mode != MODE_ON:
                await self._write(EXPORT_MODE, float(mode))

        try:
            result = await self._bracket(
                check,
                self._exporting,
                "export power",
                target,
                apply,
                undo,
                setpoint=False,
            )
        finally:
            if discharging is not None:
                await self._unforce()
        if discharging is not None and not self.stopped:
            note = f"{MADE_BY_DISCHARGING} {discharging:.0f} W"
            result = result._replace(
                detail=f"{result.detail}; {note}" if result.detail else note
            )
        return [result]
