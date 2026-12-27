"""Legs A and B: write each control and read it back, by library and by word."""

from __future__ import annotations

import logging
import math

from modbus_connection import ModbusError

from ..hybrid_inverter import export_scale
from .choosing import DECADE_OUT_OF_RANGE, _admissible, choose_probe, visibility
from .coverage import EXPORT_DISCHARGE, EXPORT_PV
from .preflight import PreflightSteps
from .probes import EXPORT_MODE, MODE_ON, Probe
from .records import ProbeResult
from .verdicts import (
    CLAMPED,
    DEVICE,
    DONGLE_REFUSAL,
    DROPPED,
    INCONCLUSIVE,
    LIBRARY,
    MATCH,
    OFF_BY,
    OUT_OF_TIME,
    REFUSED,
    SCALE_UNKNOWN,
    SCALED,
    SKIPPED,
    SLOPE_WRONG,
    STALE_READBACK,
    STOPPED,
    UNCHANGED,
    UNCURABLE,
    UNSAFE_STATE,
    classify_ratio,
)

_LOGGER = logging.getLogger(__name__)


class ReadbackSteps(PreflightSteps):
    """Write each control and check what the register then holds."""

    # -- readback: legs A and B ----------------------------------------------

    #: Controls worth a second probe value a decade below the first. A single
    #: point cannot tell a correct scale from a clamp that happens to sit on it
    #: -- both read back as the value asked for. Two points give a slope, and a
    #: clamp has a slope of zero, which no scale error can imitate.
    TWO_POINT = frozenset(
        {
            "battery_max_charge_power",
            "battery_max_discharge_power",
            "battery_forced_charge_discharge_power",
            "export_power_limit",
        }
    )

    def _expected_raw(self, probe: Probe, value: float) -> int:
        """Return what the register should hold, by the specification.

        No offset term: none of these registers has one, which V1.1.11 states
        for each. Taking the offset from `field.offset` would be the same
        mistake as taking the scale from `field.scale`.
        """
        return round(value / probe.spec_units_per_count)

    def _implicates(self, probe: Probe) -> str:
        """Say which side a decade error is on, where that can be told.

        If the map's factor already disagrees with the specification, this
        library encoded the value wrongly and the static test should have caught
        it long before any hardware was involved. If the two agree and the
        register still holds something else, the *device* is the one doing the
        arithmetic differently -- which is a finding about firmware, and the one
        worth publishing.
        """
        component = self.inverter.component(probe.component)
        resolved = component.resolved_fields.get(probe.field)
        scale = getattr(resolved.field, "scale", None) if resolved else None
        if scale is not None and not math.isclose(
            float(scale), probe.spec_units_per_count
        ):
            return LIBRARY
        return DEVICE

    async def _probe_once(
        self,
        probe: Probe,
        value: float,
        bounds: tuple[float, float],
        held: int | None = None,
    ) -> ProbeResult:
        """Write one value and read it back on both legs.

        `held` is the word the register held before this write, where that is
        not the snapshot's: a register answering it has not shown this write.
        """
        original = self.snapshot.values.get(probe.field)
        expected = self._expected_raw(probe, value)
        blank = ProbeResult(
            field=probe.field,
            register=probe.spec_register,
            spec_units_per_count=probe.spec_units_per_count,
            unit=probe.unit,
            original=original,
            written=value,
            library_read=None,
            raw_word=None,
            expected_raw=expected,
            ratio=None,
            slope=None,
            expected_slope=1.0 / probe.spec_units_per_count,
            verdict=MATCH,
            visibility=visibility(value, *bounds),
            implicates=None,
            detail=None,
        )

        failure = await self._write(probe, value)
        if failure is not None:
            self._worst(3)
            refusal = self.refusals.get(probe.field)
            if failure == REFUSED and self.direct is not True:
                return blank._replace(
                    verdict=INCONCLUSIVE, detail=f"{DONGLE_REFUSAL}: {refusal}"
                )
            return blank._replace(verdict=failure, detail=refusal)
        if self.options.dry_run:
            return blank._replace(
                verdict=SKIPPED, detail="dry run: nothing was written"
            )

        await self.clock.sleep(self.WRITE_SETTLE)
        await self._refresh(probe.component)
        library_read = self._value(probe.field)
        raw = await self._raw(probe)
        if raw is None:
            self._worst(3)
            return blank._replace(library_read=library_read, verdict=DROPPED)

        if held is None:
            held = self.snapshot.raw.get(probe.field)
        if raw == held and expected != held:
            if self.direct is not True:
                # A WiNet-S answers with the word it held before it forwarded
                # the write: its old value says nothing about the register.
                return blank._replace(
                    library_read=library_read,
                    raw_word=raw,
                    verdict=INCONCLUSIVE,
                    detail=STALE_READBACK,
                )
            self._worst(3)
            return blank._replace(
                library_read=library_read, raw_word=raw, verdict=UNCHANGED
            )

        verdict, ratio = classify_ratio(raw, expected)
        implicates = self._implicates(probe) if verdict == SCALED else None
        detail = None
        if verdict == SCALED:
            self._worst(4)
        elif verdict == OFF_BY and library_read is not None:
            low, high = bounds
            if math.isclose(float(library_read), low) or math.isclose(
                float(library_read), high
            ):
                verdict = CLAMPED
                detail = "the readback sits exactly on a bound"
            self._worst(3)
        return blank._replace(
            library_read=library_read,
            raw_word=raw,
            ratio=ratio,
            verdict=verdict,
            implicates=implicates,
            detail=detail,
        )

    async def _readback(self) -> list[ProbeResult]:
        """Walk the plan, writing and checking each control, then putting it back.

        Each control is restored the moment its own check is done rather than at
        the end of the phase, so at no point is the house carrying more than one
        of this run's values.
        """
        results: list[ProbeResult] = []
        taken = self._taken
        for probe in self.plan:
            if self._skips(probe.field):
                continue
            if self._expired("readback"):
                results.append(
                    self._skipped(probe, STOPPED if self.stopped else OUT_OF_TIME)
                )
                self._worst(3)
                continue
            # Unpacked rather than `tuple(...)`, which gives `tuple[float, ...]`
            # and loses the one thing that matters: these are a *pair*. The
            # snapshot stores them as a list because it is written to JSON, so
            # the pair-ness is a convention until something checks it. This
            # raises rather than passing a three-element bound down the call.
            low, high = self.snapshot.bounds[probe.field]
            bounds = (low, high)
            current = self.snapshot.values.get(probe.field)
            value, seen = choose_probe(probe, low, high, current, taken)
            if value is None:
                results.append(self._skipped(probe, "no admissible probe value"))
                self._worst(3)
                continue
            if not self._safe_soc_probe(probe, value):
                results.append(self._skipped(probe, UNSAFE_STATE))
                self._note(
                    f"{probe.field}: not written, because every admissible value "
                    "was too close to the battery's actual level to be safe"
                )
                self._worst(3)
                continue
            taken.append(value)
            self._step(f"{probe.field}, writing {value:g} {probe.unit}".strip())
            lifted = await self._lift_export_mode(probe)
            handed = False
            if probe.field == "export_power_limit":
                await self._measure_export_scale()
                handed = not lifted and self._handed_while_off()
                if not handed and (unsafe := self._export_limit_unsafe()) is not None:
                    results.append(self._skipped(probe, unsafe))
                    self._worst(3)
                    if lifted:
                        await self._lower_export_mode()
                    continue
            if handed:
                # For this register's own readback alone, and gone before any
                # check that switches the limitation on.
                self.export_write_scale = 1
            try:
                first = await self._walk_one(probe, value, bounds, taken, seen)
            finally:
                if handed:
                    self.export_write_scale = None
            results.append(first)
            if lifted:
                # Straight back down, before the next probe rather than at the
                # end of the phase. While it is up the house is capped at
                # whatever 13074 holds, and 13074 is holding a probe value --
                # so every second of this is a second of real curtailment.
                await self._lower_export_mode()
        export = next(
            (probe for probe in self.plan if probe.field == "export_power_limit"),
            None,
        )
        left_out = self.options.skip | self.options.futile
        if (
            "export_write_scale" not in self.conditions
            and not {EXPORT_PV, EXPORT_DISCHARGE} <= left_out
            and export is not None
            and not self.stopped
        ):
            # The export check still writes 13074, and at the wrong factor it
            # lands a decade off: the scale is asked whether or not the
            # readback of the same register ran -- left out as established or
            # as futile, or with no value it could write. With feed-in
            # limitation off the probe declines, so the mode is lifted for it
            # exactly as it is for the readback, and on the same leave.
            lifted = await self._lift_export_mode(export)
            try:
                await self._measure_export_scale()
            finally:
                if lifted:
                    await self._lower_export_mode()
        return results

    async def _walk_one(
        self,
        probe: Probe,
        value: float,
        bounds: tuple[float, float],
        taken: list[float],
        seen: str | None,
    ) -> ProbeResult:
        """Write one control, read it on both legs, and put it straight back."""
        first = await self._probe_once(probe, value, bounds)
        if seen == DECADE_OUT_OF_RANGE:
            self._note(
                f"{probe.field}: its bounds have no room for a value ten times "
                "larger or smaller, so a scale error here could only ever show "
                "as a refusal"
            )
        if probe.field in self.TWO_POINT and first.verdict in (MATCH, SCALED):
            first = await self._slope(probe, first, bounds, taken)
        await self._put_back(probe)
        return first

    async def _slope(
        self,
        probe: Probe,
        first: ProbeResult,
        bounds: tuple[float, float],
        taken: list[float],
    ) -> ProbeResult:
        """Add a second point a decade down, and check the slope between them."""
        second_value = first.written / 10 if first.written else None
        # Checked against the register's own resolution rather than against the
        # entity's step. The step is what a slider offers a person, and a decade
        # below a step-sized value is usually not step-sized itself -- 70 W is a
        # tenth of 700 W and not a multiple of the 100 W the number entity moves
        # in. The register holds tens of watts and will take it, which is all
        # this second point needs; the *first* point stays on the step, because
        # that one is meant to be a value a user could also have written.
        if second_value is None or not _admissible(
            second_value,
            bounds[0],
            bounds[1],
            probe.spec_units_per_count,
            probe.spec_units_per_count,
            None,
        ):
            return first._replace(
                detail="one point only: no admissible second value a decade away"
            )
        taken.append(second_value)
        self._step(f"{probe.field}, second point {second_value:g} {probe.unit}".strip())
        second = await self._probe_once(probe, second_value, bounds, first.raw_word)
        if second.raw_word is None or first.raw_word is None:
            return first._replace(
                detail=f"one point only: the second point came back {second.verdict!r}"
            )
        if second.detail == STALE_READBACK:
            # The first point's word again, through a dongle: its cache, and no
            # clamp.
            return first._replace(detail=f"one point only: {STALE_READBACK}")
        span = first.written - second_value  # type: ignore[operator]
        if span == 0:
            return first
        slope = (first.raw_word - second.raw_word) / span
        expected = 1.0 / probe.spec_units_per_count
        verdict = first.verdict
        detail = first.detail
        if math.isclose(slope, 0.0, abs_tol=1e-9):
            verdict = CLAMPED
            detail = "two points, one answer: the device is clamping"
            self._worst(3)
        elif not math.isclose(slope, expected, rel_tol=0.01):
            verdict = SLOPE_WRONG
            self._worst(4)
        return first._replace(slope=slope, verdict=verdict, detail=detail)

    def _skipped(self, probe: Probe, reason: str) -> ProbeResult:
        """Return a recorded non-result: never a pass, never a failure."""
        return ProbeResult(
            field=probe.field,
            register=probe.spec_register,
            spec_units_per_count=probe.spec_units_per_count,
            unit=probe.unit,
            original=self.snapshot.values.get(probe.field),
            written=None,
            library_read=None,
            raw_word=None,
            expected_raw=None,
            ratio=None,
            slope=None,
            expected_slope=1.0 / probe.spec_units_per_count,
            verdict=SKIPPED,
            visibility=DECADE_OUT_OF_RANGE,
            implicates=None,
            detail=reason,
        )

    async def _lift_export_mode(self, probe: Probe) -> bool:
        """Switch feed-in limitation on for an export-limit probe, if allowed.

        Without this, leg B never runs on register 13074 at a house whose mode
        is off -- which is most of them. The register ignores writes entirely
        while 13087 is off, so the probe reports `UNCHANGED` and the one leg
        that can catch a cap read a decade *too large* is simply not performed.
        Leg C cannot cover for it: a cap ten times too big leaves the export
        where it was, which is indistinguishable from the write doing nothing.

        So without it the register with the only firmware quirk this project
        has found is also the one whose readback is routinely unavailable. It
        is lifted only where the owner granted `--enable-export-limit`, because
        switching this on curtails a real house.

        Returns whether a lift was sent, so the caller can put it straight
        back: answered or not, because a lost answer may have landed.
        """
        if probe.field != "export_power_limit" or not self.options.enable_export_limit:
            return False
        if self.snapshot.values.get(EXPORT_MODE.field) in (None, MODE_ON):
            # On already, or with no word to switch it back to.
            return False
        await self._write(EXPORT_MODE, MODE_ON)
        return True

    async def _lower_export_mode(self) -> None:
        """Put feed-in limitation back after `_lift_export_mode`.

        Back to the *snapshot's* word, not to a named "off". Nothing in this
        module restores a register to a default, because a default is a guess
        about what the owner wanted and the snapshot is a measurement of it.
        """
        was = self.snapshot.values.get(EXPORT_MODE.field)
        if was is not None:
            await self._write(EXPORT_MODE, float(was))

    async def _measure_export_scale(self) -> None:
        """Ask how this firmware writes 13074, before writing it.

        The firmwares differ -- three houses multiply the word by ten, fwitten
        stores it as handed -- and a probe written at the wrong factor is
        refused or lands a decade off, which leg B would then report as a
        finding about the register when it is a finding about this run. So
        the run writes at the factor the device states, as the integration's
        entity does, and leg B checks the *register*: whatever the factor, a
        right write leaves the watts asked for.

        Never lifts the mode itself: `_lift_export_mode` has already done that
        where it was allowed, and where it was not the register ignores every
        write anyway. The probe's one write changes nothing on either firmware.

        Where the probe cannot answer, the factor measured on this exact
        firmware is used (`export_scale.WRITE_SCALE_ON_FIRMWARE`), and where
        there is none 13074 is not written by any check: a factor is never
        guessed.

        A simulator is not asked. It stores every word as handed, so it is a
        1:1 firmware by construction, and the probe declines there -- the
        seed's held limit leaves no word that changes nothing.
        """
        if self.options.simulated:
            self.export_write_scale = 1
            self.conditions["export_write_scale"] = None
            self._note(
                "a simulator stores the export limit's word as handed, so it "
                "was written 1:1 rather than asked"
            )
            return
        moved_before = "export_power_limit" in (self.snapshot.moved or [])
        if not self.options.dry_run:
            # The probe writes 13074 past `_write`, so it counts as touched and
            # moved before it does: neither a dongle restore nor a repair can
            # leave it out (`Snapshot.moved`). It is not given leave to lift
            # 13087, so that one it only reads.
            await self._touch("export_power_limit")
        try:
            result = await export_scale.async_probe(
                self.inverter, dry_run=self.options.dry_run
            )
        except (ModbusError, TimeoutError, OSError) as err:
            # Raised by the reads before its write, so nothing went out.
            self.conditions["export_write_scale"] = None
            await self._export_limit_unmoved(moved_before)
            reason = f"{type(err).__name__}: {err}"
            if (factor := self._factor_on_firmware()) is not None:
                self.conditions["export_write_scale"] = {
                    **export_scale.document(export_scale.Result(None, reason)),
                    "written_at": factor,
                }
            self._note(
                "the export limit's write scale could not be asked"
                f"{self._instead(factor)}: {reason}"
            )
            await self._keep_export_scale(factor)
            return
        block = export_scale.document(result)
        self.conditions["export_write_scale"] = block
        if result.left_changed:
            self._worst(5)
        if result.write_units_per_count is None:
            if not result.left_changed:
                await self._export_limit_unmoved(moved_before)
            factor = self._factor_on_firmware()
            block["written_at"] = factor
            self._export_mode_read = result.mode
            self._note(
                "the export limit's write scale was not determined"
                f"{self._instead(factor)}: {result.reason}"
            )
            await self._keep_export_scale(factor)
            return
        block["written_at"] = result.write_units_per_count
        await self._keep_export_scale(result.write_units_per_count)

    async def _keep_export_scale(self, factor: int | None) -> None:
        """Write 13074 at `factor` from here on, and tell the snapshot so."""
        self.export_write_scale = factor
        if factor is None:
            return
        self.snapshot.export_write_scale = factor
        if self._on_snapshot is not None and not self.options.dry_run:
            # Before the first limit goes out at this factor: a repair after a
            # run that died has no other way to know it.
            await self._on_snapshot(self.snapshot)

    def _factor_on_firmware(self) -> int | None:
        """Return the factor measured on this exact firmware, or None.

        `export_scale.fallback` with the limitation's state left out: what it
        adds for a limitation that is off holds only while it stays off, and
        a run switches it on (`_handed_while_off`).
        """
        return export_scale.fallback(self.inverter.firmware_strings, None)

    def _instead(self, factor: int | None) -> str:
        """Say what a run without the probe's answer does about 13074."""
        if factor is None:
            return ", and this firmware has no measured one, so it was not written"
        return (
            ", so it was written at the one measured on this firmware ("
            + export_scale.ANSWERS[factor]
            + ")"
        )

    def _handed_while_off(self) -> bool:
        """Whether 13074's own readback may write the word as handed.

        Only with no factor known, feed-in limitation read as off and left
        off: every firmware measured to multiply ignores a write then, and
        every one measured to store it stores it as handed
        (`export_scale.fallback`). Never for a check that switches the
        limitation on.
        """
        if self.export_write_scale is not None or self.options.dry_run:
            return False
        if export_scale.fallback((), self._export_mode_read) is None:
            return False
        asked = self.conditions.get("export_write_scale")
        if isinstance(asked, dict):
            asked["written_at"] = 1
            asked["written_while_off"] = True
        self._note(
            "the export limit was written as handed for its readback alone: "
            "feed-in limitation is off, where a firmware that multiplies "
            "ignores the write"
        )
        return True

    async def _export_limit_unmoved(self, moved_before: bool) -> None:
        """Take 13074 off the change log again where the scale probe moved nothing.

        Left on it, a restore through a WiNet-S would write the snapshot's word
        with no factor known, and a multiplying firmware stores ten times it.
        """
        moved = self.snapshot.moved
        if moved_before or moved is None or "export_power_limit" not in moved:
            return
        moved.remove("export_power_limit")
        if self._on_snapshot is not None:
            await self._on_snapshot(self.snapshot)

    def _export_limit_unsafe(self) -> str | None:
        """Say why 13074 may not be written here, or None (`SCALE_UNKNOWN`).

        On a cable too, and at a house holding 0 W: its restore needs no
        factor, the test value does.
        """
        if self.options.dry_run or self.export_write_scale is not None:
            return None
        asked = self.conditions.get("export_write_scale")
        if asked is not None and asked["wrote"] is None:
            # Declined for what the house holds, not for a lost or busy link.
            return f"{SCALE_UNKNOWN}, {UNCURABLE}"
        return SCALE_UNKNOWN

    async def _put_back(self, probe: Probe) -> None:
        """Restore one control immediately after its own check.

        Gated on what was sent (`Snapshot.moved`), not on what answered: a
        write whose answer was lost may have landed, and left for the final
        restore it would sit in the house through every check in between.
        """
        original = self.snapshot.values.get(probe.field)
        moved = self.snapshot.moved
        if original is None or moved is None or probe.field not in moved:
            return
        await self._write_back(
            probe, float(original), self.snapshot.raw.get(probe.field)
        )
