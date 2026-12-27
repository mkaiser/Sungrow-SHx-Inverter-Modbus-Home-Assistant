"""Writes that change nothing the house runs on, for the controls nothing else writes.

The readback walk writes the controls with a scale; the behavioural checks
write the ones whose effect can be watched. That leaves controls the
integration offers that no run ever wrote: backup mode, load control, the
weekend discharge enable, the forced-charging schedule's second window, and
every option of the EMS mode but forced. And it leaves the numbers' bounds,
which the integration's sliders take from a table, never from a device.

Each check here writes only what cannot change how the house runs, and puts
the snapshot's word back straight after:

- **write path**: the snapshot's own word, written back to itself. Taken is
  the write path proven; refused over a cable is the register not taking
  writes, and through a dongle settles nothing (`DONGLE_REFUSAL`).
- **window 2 encoding**: the second forced-charging window and the days,
  written to other values and read back by raw word -- only while the
  schedule is off, when no window can start a charge, and only over a cable,
  where a readback is the register.
- **upper bound**: one value a step above each number's maximum. Refused over
  a cable is the bound enforced; taken is a bound the firmware does not enforce, and the
  word goes back at once. A state-of-charge floor is raised only where the
  battery stands well above it, as the readback walk guards it.
- **EMS mode options**: each documented option of 13050 written once, the
  snapshot's word straight after each. Refused over a cable is an option
  this firmware does not have.
- **feed-in ratio write**: 13088 written once to a ratio that caps no less
  than the house's own (or 99 % where it holds 100 %), and read back with
  13074 beside it: whether the ratio is stored as handed, and whether the
  limit in watts follows it. Recorded for the wanted list, not yet a control.
  It may move 13074, so it runs only where this run measured 13074's write
  factor, which is what puts 13074 back through a dongle; 13088 goes back
  first, 13074 after it, feed-in limitation last (`restore.restore_order`).

Every write is touched into the snapshot first, and the ordinary restore puts
every word back again, checked.
"""

from __future__ import annotations

from .effects import EffectSteps
from .probes import (
    BACKUP_MODE,
    EMS_MODE,
    EMS_OPTIONS,
    EXPORT_MODE,
    FEED_IN_RATIO,
    LOAD_ENABLE,
    LOAD_MODE,
    MODE_ON,
    PROBES,
    WEEKEND_DISCHARGE,
    WINDOW_2,
    WINDOW_2_ENABLE,
    WINDOW_OFF,
    Probe,
    bound_check,
    bounded_probes,
)
from .records import EffectResult
from .verdicts import (
    CLAMPED,
    CONFIRMED,
    DONGLE_REFUSAL,
    DROPPED,
    INCONCLUSIVE,
    NO_EFFECT,
    REFUSED,
    UNCURABLE,
)

#: The no-op checks: a name, and the registers it writes back to themselves.
WRITE_PATHS: tuple[tuple[str, tuple[Probe, ...]], ...] = (
    ("backup mode write path", (BACKUP_MODE,)),
    ("load control write path", (LOAD_ENABLE, LOAD_MODE)),
    ("weekend discharge enable write path", (WEEKEND_DISCHARGE,)),
)

WINDOW_2_CHECK = "forced-charging window 2 encoding"
FEED_IN_RATIO_CHECK = "feed-in ratio write"

#: 13088's counts at 100 %, and the step the check moves it by: 10 %.
RATIO_FULL = 1000
RATIO_STEP = 100
#: The steps 13074 is kept in on B001, in W.
LIMIT_STEP_W = 10
EMS_CHECK = "EMS mode options"


def row(
    check: str,
    verdict: str,
    detail: str,
    *,
    commanded: float | None = None,
    unit: str = "",
) -> EffectResult:
    """Return a check's row: what was written and what came of it."""
    return EffectResult(
        check=check,
        observable="the register's answer",
        commanded=commanded,
        commanded_unit=unit,
        before=None,
        during=None,
        after=None,
        before_mad=None,
        during_mad=None,
        after_mad=None,
        drift=None,
        delta=None,
        ratio=None,
        verdict=verdict,
        detail=detail,
    )


class WritePathSteps(EffectSteps):
    """The checks above, after the behavioural phase and before the restore."""

    async def _write_paths(self) -> list[EffectResult]:
        """Run every check this run has the snapshot and the leave for."""
        if self.options.simulated or not self.options.write_paths:
            return []
        if self.options.dry_run:
            # Every one of them judges what a write did; a dry run sends none.
            return []
        results: list[EffectResult] = []
        for check, probes in WRITE_PATHS:
            results.extend(await self._no_op(check, probes))
        results.extend(await self._window_2())
        if self.options.bounds:
            for probe in bounded_probes():
                results.extend(await self._upper_bound(probe))
        results.extend(await self._ems_options())
        results.extend(await self._feed_in_ratio_write())
        return results

    # -- helpers ---------------------------------------------------------------

    async def _word(self, probe: Probe, word: int) -> str | None:
        """Write one raw word, keeping the exception a refusal came back with."""
        failure = await self._write_word(probe, word)
        if failure is not None and self._word_error is not None:
            self.refusals[probe.field] = self._word_error
        return failure

    def _ready(self, check: str, probes: tuple[Probe, ...]) -> bool:
        """Whether this run may write `probes` for `check`, noting why not."""
        if self._skips(check):
            return False
        if self._expired("effect"):
            self._note(f"{check}: not run, the run ran out of time")
            return False
        unrestorable = [p.field for p in probes if p.field in self.unrestorable]
        if unrestorable:
            # Preflight left these out because their own value would not go
            # back; a write here would make the restore try, and fail, anyway.
            self._note(
                f"{check}: not run, {', '.join(unrestorable)} holds a value the "
                "device does not take back now, so a write could not be undone"
            )
            return False
        leave = next((p.leave for p in probes if p.leave is not None), None)
        if leave is not None and not getattr(self.options, leave):
            self._note(f"{check}: not given leave ({leave.replace('_', ' ')})")
            return False
        missing = [p.field for p in probes if p.field not in self.snapshot.raw]
        if missing:
            self._note(
                f"{check}: not run, {', '.join(missing)} could not be read "
                f"before the run or this model does not have it, {UNCURABLE}"
            )
            return False
        return True

    # -- the checks --------------------------------------------------------------

    async def _no_op(self, check: str, probes: tuple[Probe, ...]) -> list[EffectResult]:
        """Write each register's own word back to it."""
        if not self._ready(check, probes):
            return []
        self._step(check)
        answers = []
        for probe in probes:
            word = self.snapshot.raw[probe.field]
            failure = await self._word(probe, word)
            answers.append((probe, word, failure))
        failures = [(p, f) for p, _w, f in answers if f is not None]
        detail = "; ".join(
            f"{probe.spec_register} took its own word {word}"
            if failure is None
            else f"{probe.spec_register} {failure}: {self.refusals.get(probe.field)}"
            for probe, word, failure in answers
        )
        if not failures:
            return [row(check, CONFIRMED, detail)]
        self._worst(3)
        if any(f == DROPPED for _p, f in failures):
            return [row(check, DROPPED, detail)]
        if self.direct is not True:
            return [row(check, INCONCLUSIVE, f"{DONGLE_REFUSAL}: {detail}")]
        return [row(check, REFUSED, detail)]

    async def _window_2(self) -> list[EffectResult]:
        """Write the second window and the days elsewhere, and read them back."""
        if not self._ready(WINDOW_2_CHECK, (WINDOW_2_ENABLE, *WINDOW_2)):
            return []
        if self.snapshot.raw[WINDOW_2_ENABLE.field] != WINDOW_OFF:
            self._note(
                f"{WINDOW_2_CHECK}: not run, the forced-charging schedule is on, "
                f"so a window written could charge from the grid, {UNCURABLE}"
            )
            return []
        if self.direct is not True:
            self._note(
                f"{WINDOW_2_CHECK}: not run, a readback is only the register over "
                f"a cable, {UNCURABLE}"
            )
            return []
        self._step(WINDOW_2_CHECK)
        mismatches: list[str] = []
        failures: list[str] = []
        unread: list[str] = []
        for probe in WINDOW_2:
            original = self.snapshot.raw[probe.field]
            word = _elsewhere(probe, original)
            failure = await self._word(probe, word)
            if failure is not None:
                failures.append(f"{probe.spec_register} {failure}")
            else:
                await self.clock.sleep(self.WRITE_SETTLE)
                raw = await self._raw(probe)
                if raw is None:
                    # A lost read is not a mismatch: it says nothing either way.
                    unread.append(
                        f"{probe.spec_register} wrote {word}, the read was lost"
                    )
                elif raw != word:
                    mismatches.append(f"{probe.spec_register} wrote {word}, read {raw}")
            # Back whatever the answer was: a write whose answer was lost may
            # have landed.
            await self._word(probe, original)
        if failures:
            self._worst(3)
            verdict = DROPPED if any(DROPPED in f for f in failures) else REFUSED
            return [
                row(WINDOW_2_CHECK, verdict, "; ".join(failures + mismatches + unread))
            ]
        if unread and not mismatches:
            self._worst(3)
            return [row(WINDOW_2_CHECK, INCONCLUSIVE, "; ".join(unread))]
        if mismatches:
            self._worst(3)
            return [row(WINDOW_2_CHECK, NO_EFFECT, "; ".join(mismatches + unread))]
        return [
            row(
                WINDOW_2_CHECK,
                CONFIRMED,
                f"{len(WINDOW_2)} registers read back the word written, schedule off",
            )
        ]

    async def _upper_bound(self, probe: Probe) -> list[EffectResult]:
        """Offer one step above the maximum, and see what the device makes of it."""
        check = bound_check(probe.field)
        if not self._ready(check, (probe,)):
            return []
        bounds = self.snapshot.bounds.get(probe.field)
        if bounds is None:
            self._note(f"{check}: not run, its bounds could not be resolved")
            return []
        high = float(bounds[1])
        value = high + probe.step
        if not self._safe_soc_probe(probe, value):
            self._note(
                f"{check}: not run, {value:g} {probe.unit} is not well below the "
                "battery's level, and a floor raised past it would charge from the grid"
            )
            return []
        if probe.field == "battery_forced_charge_discharge_power" and (
            self.snapshot.raw.get(EMS_MODE.field) == 2
        ):
            self._note(
                f"{check}: not run, the house is in forced mode itself, so a forced "
                f"power above the maximum would act, {UNCURABLE}"
            )
            return []
        self._step(check)
        word = round(value / probe.spec_units_per_count)
        original = self.snapshot.raw[probe.field]
        failure = await self._word(probe, word)
        refusal = self.refusals.get(probe.field)
        raw: int | None = None
        if failure is None and self.direct is True:
            await self.clock.sleep(self.WRITE_SETTLE)
            raw = await self._raw(probe)
        # Back at once whatever the answer was: a write whose answer was lost,
        # or one a dongle refused, may have landed above the maximum.
        await self._word(probe, original)
        if failure == REFUSED and self.direct is not True:
            # Not the bound enforced: through a dongle the value may have
            # landed, and went back above with the original.
            self._worst(3)
            return [
                row(
                    check,
                    INCONCLUSIVE,
                    f"{value:g} {probe.unit} {DONGLE_REFUSAL}: {refusal}",
                    commanded=value,
                    unit=probe.unit,
                )
            ]
        if failure == REFUSED:
            return [
                row(
                    check,
                    CONFIRMED,
                    f"refused {value:g} {probe.unit}, above the maximum {high:g}: "
                    f"{refusal}",
                    commanded=value,
                    unit=probe.unit,
                )
            ]
        if failure is not None:
            self._worst(3)
            return [row(check, DROPPED, failure, commanded=value, unit=probe.unit)]
        if self.direct is not True:
            # Through a known dongle every later run would take it again and
            # say the same, so it is noted as waiting cannot change it: the
            # next runs leave it out (`ledger.futile`) rather than write a
            # value over the battery's ceiling each time. An unknown transport
            # may be a cable next time, so it is left to `attempts.MAX_ATTEMPTS`.
            cure = f", {UNCURABLE}" if self.direct is False else ""
            return [
                row(
                    check,
                    INCONCLUSIVE,
                    f"took {value:g} {probe.unit}; a dongle's readback cannot say "
                    f"whether it was stored{cure}",
                    commanded=value,
                    unit=probe.unit,
                )
            ]
        if raw is None:
            # A lost read is not a stored value: `NO_EFFECT` would record the
            # bound as not enforced, established, and never ask again.
            self._worst(3)
            return [
                row(
                    check,
                    INCONCLUSIVE,
                    f"took {value:g} {probe.unit}; the read after it was lost, so "
                    "whether it was stored is not known",
                    commanded=value,
                    unit=probe.unit,
                )
            ]
        if raw < word:
            # A word below the one written is not a clamp by itself. A register
            # that rounds to its own step stores less than it was given and
            # still lands above the maximum, and reporting that as a clamp
            # records a bound the device does not enforce -- `CLAMPED` counts
            # as established, so the check is never asked again. Only a stored
            # value at or under the maximum is the device holding the line.
            stored = raw * probe.spec_units_per_count
            if stored <= high:
                return [
                    row(
                        check,
                        CLAMPED,
                        f"took {value:g} {probe.unit} and stored "
                        f"{stored:g} {probe.unit}, at or under the maximum "
                        f"{high:g}",
                        commanded=value,
                        unit=probe.unit,
                    )
                ]
            return [
                row(
                    check,
                    NO_EFFECT,
                    f"took {value:g} {probe.unit} and stored "
                    f"{stored:g} {probe.unit}, still above the maximum "
                    f"{high:g}: the bound is not enforced, the register only "
                    "rounded to its own step",
                    commanded=value,
                    unit=probe.unit,
                )
            ]
        return [
            row(
                check,
                NO_EFFECT,
                f"took and stored {value:g} {probe.unit}, above the maximum "
                f"{high:g}: the bound is not enforced",
                commanded=value,
                unit=probe.unit,
            )
        ]

    async def _ems_options(self) -> list[EffectResult]:
        """Write each documented EMS mode once, the snapshot's word after each."""
        if not self._ready(EMS_CHECK, (EMS_MODE,)):
            return []
        self._step(EMS_CHECK)
        original = self.snapshot.raw[EMS_MODE.field]
        answers: dict[int, str] = {}
        for word in EMS_OPTIONS:
            if word == original:
                answers[word] = "held before the run"
                continue
            failure = await self._word(EMS_MODE, word)
            answers[word] = (
                "taken"
                if failure is None
                else f"{failure}: {self.refusals.get(EMS_MODE.field)}"
            )
            await self._word(EMS_MODE, original)
        self.conditions["ems_mode_options"] = {str(k): v for k, v in answers.items()}
        detail = "; ".join(f"{word}: {answer}" for word, answer in answers.items())
        if any(answer.startswith(DROPPED) for answer in answers.values()):
            self._worst(3)
            return [row(EMS_CHECK, DROPPED, detail)]
        if any(answer.startswith(REFUSED) for answer in answers.values()):
            if self.direct is not True:
                # Not an option this firmware lacks: see `DONGLE_REFUSAL`.
                self._worst(3)
                return [row(EMS_CHECK, INCONCLUSIVE, f"{DONGLE_REFUSAL}: {detail}")]
            return [row(EMS_CHECK, REFUSED, detail)]
        return [row(EMS_CHECK, CONFIRMED, detail)]

    async def _feed_in_ratio_write(self) -> list[EffectResult]:
        """Write 13088 once, read it and 13074 back, and put both back."""
        check = FEED_IN_RATIO_CHECK
        if not self._ready(check, (FEED_IN_RATIO, EXPORT_MODE)):
            return []
        limit_probe = next(p for p in PROBES if p.field == "export_power_limit")
        limit = self.snapshot.values.get(limit_probe.field)
        if limit is None:
            self._note(
                f"{check}: not run, 13074 could not be read before the run, so a "
                f"move of it could not be put back, {UNCURABLE}"
            )
            return []
        if self.export_write_scale is None:
            # Not uncurable: a later run may measure it.
            self._note(
                f"{check}: not run, this run did not measure how the firmware "
                "writes 13074, and a write to 13088 may move 13074, which "
                "could then not be put back"
            )
            return []
        held = int(self.snapshot.raw[FEED_IN_RATIO.field])
        mode = int(self.snapshot.raw[EXPORT_MODE.field])
        maximum = self._value("export_power_limit_max")
        lift = mode != MODE_ON
        if lift and (maximum is None or float(limit) < float(maximum)):
            self._note(
                f"{check}: not run, feed-in limitation is off, and switching it "
                f"on would cap export at the {float(limit):.0f} W 13074 holds"
            )
            return []
        if held < RATIO_FULL - RATIO_STEP:
            target = held + RATIO_STEP  # a higher cap: caps less than now
        elif held < RATIO_FULL:
            target = RATIO_FULL
        else:
            target = RATIO_FULL - RATIO_STEP // 10  # 99 %, a cap nothing reaches
        self._step(check)
        # 100 % is 13074's own maximum (5623), which on a 5 kW inverter is
        # 6020 W and not its rating.
        full = maximum or self._value("inverter_rated_output")
        if lift and (failure := await self._word(EXPORT_MODE, MODE_ON)) is not None:
            # A lift whose answer was lost may have landed: back at once.
            await self._word(EXPORT_MODE, mode)
            return [self._ratio_row(failure, "13087 did not take 0xAA", target)]
        # 13074 may follow the ratio: touched, so the restore checks it.
        await self._touch(limit_probe.field)
        failure = await self._word(FEED_IN_RATIO, target)
        ratio_after = limit_after = None
        if failure is None:
            await self.clock.sleep(self.WRITE_SETTLE)
            # A component that did not answer keeps its last values, which
            # are the ratio from before the write.
            if await self._refresh(FEED_IN_RATIO.component):
                ratio_after = self._value(FEED_IN_RATIO.field)
                limit_after = self._value(limit_probe.field)
        # Back at once, in the restore's order; the restore checks them again.
        await self._word(FEED_IN_RATIO, held)
        await self._write(limit_probe, float(limit))
        if lift:
            await self._word(EXPORT_MODE, mode)
        if failure is not None:
            return [self._ratio_row(failure, f"13088 {failure}", target)]
        expected = None if not full else target / RATIO_FULL * float(full)
        detail = (
            f"13088 held {held / 10:g} %, written {target / 10:g} %, read back "
            f"{ratio_after!r} %; 13074 held {float(limit):.0f} W, read "
            f"{limit_after!r} W"
            + ("" if expected is None else f" ({expected:.0f} W would follow)")
            + ("" if self.direct is True else "; through a dongle, a cache")
        )
        # The limit is kept in steps of 10 W and the ratio read back from it, so
        # it may come back a step lower: 98.8 % for 99 % of 6020 W.
        slack = 0 if not full else LIMIT_STEP_W / float(full) * RATIO_FULL + 1
        stored = (
            ratio_after is not None
            and round(float(ratio_after) * 10) != held
            and abs(float(ratio_after) * 10 - target) <= min(slack, RATIO_STEP / 20)
        )
        if stored:
            verdict = CONFIRMED
        elif ratio_after is None or self.direct is not True:
            # Not read, or read from a dongle's cache: `NO_EFFECT` is kept as
            # established and never asked again.
            self._worst(3)
            verdict = INCONCLUSIVE
            if ratio_after is None:
                detail += "; the read after the write was lost"
        else:
            verdict = NO_EFFECT
        return [row(check, verdict, detail, commanded=target / 10, unit="%")]

    def _ratio_row(self, failure: str, detail: str, target: int) -> EffectResult:
        """Return the row for a write of the feed-in ratio check that failed."""
        self._worst(3)
        verdict = failure
        if failure != DROPPED:
            verdict = REFUSED if self.direct is True else INCONCLUSIVE
            if self.direct is not True:
                detail = f"{DONGLE_REFUSAL}: {detail}"
        return row(
            FEED_IN_RATIO_CHECK, verdict, detail, commanded=target / 10, unit="%"
        )


def _elsewhere(probe: Probe, original: int) -> int:
    """Return a legal word for `probe` that is not the one it holds."""
    if probe.exact:
        return next(word for word in probe.exact if word != original)
    low, high = int(probe.minimum), int(probe.maximum)
    span = high - low + 1
    return low + (original - low + span // 2) % span
