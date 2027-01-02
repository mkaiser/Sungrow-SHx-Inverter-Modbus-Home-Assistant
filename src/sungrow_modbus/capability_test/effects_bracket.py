"""How leg C judges a write: one window before, one during, one after."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
import logging
import math

from ..hybrid_inverter.derived import RUNNING_STATES
from .choosing import discharge_floor, under_cap
from .probes import (
    BACKUP_MODE,
    EMS_FORCED,
    EMS_MODE,
    FORCE_STOP,
    FORCED_CMD,
    PROBES,
    Probe,
)
from .readback import ReadbackSteps
from .records import EffectResult, Sample
from .states import is_running
from .thresholds import (
    CLAMP_TOLERANCE,
    DRIFT_ABS_W,
    DRIFT_FRACTION,
    EFFECT_FLOOR_W,
    FORCED_EFFECT_W,
    FORCED_START_WAIT,
    LANDING_CLEAR_W,
    SAMPLE_INTERVAL,
    SETTLE,
    SIGNIFICANCE,
    STABLE_MAD_W,
    STOP_BRACKET_W,
    STOPPED_W,
    WINDOW,
    WINDOW_MIN_SAMPLES,
    WINDOW_START_W,
)
from .verdicts import (
    CONFIRMED,
    DECADES,
    DROPPED,
    EFFECT_SCALED,
    INCONCLUSIVE,
    NO_EFFECT,
    REFUSED,
    SCALED,
    SIGN_INVERTED,
    SKIPPED,
    STOPPED,
    classify_ratio,
    mad,
    median,
)

_LOGGER = logging.getLogger(__name__)

#: The forced charge and discharge power, written before every forced command.
FORCED_POWER = next(
    row for row in PROBES if row.field == "battery_forced_charge_discharge_power"
)


class BracketSteps(ReadbackSteps):
    """Command the battery, watch the power, and say what the watching settles."""

    # -- effect: leg C -------------------------------------------------------

    EFFECT_TOLERANCE = 0.25
    """How far a measured power may sit from the value that commanded it and
    still count as obedience. Generous on purpose: the question this leg
    answers is which *decade* the inverter is working in, and a check tight
    enough to argue about 15 % would spend its verdicts on taper and ramp rate."""

    DECADE_TOLERANCE = EFFECT_TOLERANCE
    """How loosely a measured power may sit around ten times, or a tenth of,
    what was commanded: as loosely as around the command itself. It was 0.35,
    which took 174.5 W of a 1250 W discharge, 0.14 of it, for a tenth: a
    discharge the full AC side held back, judged a scale fault (bigz2012's
    SH10RS on P073)."""

    async def _window(
        self, observable: Callable[[Sample], float | None]
    ) -> list[float]:
        """Collect one window of samples, or nothing where too few were read.

        Nothing either once the run is asked to stop: what it cut short is no
        measurement.

        A value that is None is no sample, and a lost read gives None
        (`_sample`). Under `WINDOW_MIN_SAMPLES` the window did not read: its
        callers ask only whether it is empty.
        """
        values: list[float] = []
        deadline = self.clock.monotonic() + WINDOW
        while self.clock.monotonic() < deadline and not self.stopped:
            sample = await self._sample()
            value = observable(sample)
            if value is not None:
                values.append(float(value))
            self._note_members()
            await self._wait(SAMPLE_INTERVAL)
        if self.stopped or len(values) < WINDOW_MIN_SAMPLES:
            return []
        return values

    def _note_members(self) -> None:
        """Keep one reading of each member's battery power, where one is taken."""
        if self._member_samples is None or self._members_battery is None:
            return
        try:
            readings = self._members_battery()
        except Exception:
            # A reading beside the verdict must never cost the check.
            _LOGGER.exception("The cluster members' battery power did not read")
            return
        for label, value in readings.items():
            kept = self._member_samples.setdefault(label, [])
            if value is not None:
                kept.append(float(value))

    async def _watched_window(
        self,
        observable: Callable[[Sample], float | None],
        members: dict[str, dict[str, float | None]],
        phase: str,
    ) -> list[float]:
        """Collect one window, and the members' median battery power beside it."""
        if self._members_battery is None:
            return await self._window(observable)
        self._member_samples = {}
        try:
            values = await self._window(observable)
        finally:
            samples, self._member_samples = self._member_samples, None
        for label, kept in samples.items():
            members.setdefault(label, {})[phase] = median(kept) if kept else None
        return values

    def _decade(self, observed: float, commanded: float) -> float | None:
        """Return the decade `observed` sits at relative to `commanded`, if any."""
        if commanded == 0:
            return None
        for decade in DECADES:
            if math.isclose(
                observed, commanded * decade, rel_tol=self.DECADE_TOLERANCE
            ):
                return decade
        return None

    async def _bracket(
        self,
        check: str,
        observable: Callable[[Sample], float | None],
        observable_label: str,
        commanded: float | None,
        apply: Callable[[], Awaitable[str | None]],
        undo: Callable[[], Awaitable[None]],
        *,
        setpoint: bool,
        expect_stop: bool = False,
        expect_start: bool = False,
        commanded_unit: str = "W",
        settle: float | None = None,
        recovery: float = SETTLE,
        resumes_within: float = 0.0,
        holds: tuple[tuple[Probe, int], ...] = (),
    ) -> EffectResult:
        """Measure one setting's effect, with the members' battery power beside it.

        `_judged` is the measurement; this adds what `members_battery` read
        during its windows, which no verdict looks at.
        """
        members: dict[str, dict[str, float | None]] = {}
        result = await self._judged(
            check,
            observable,
            observable_label,
            commanded,
            apply,
            undo,
            members,
            setpoint=setpoint,
            expect_stop=expect_stop,
            expect_start=expect_start,
            commanded_unit=commanded_unit,
            settle=settle,
            recovery=recovery,
            resumes_within=resumes_within,
            holds=holds,
        )
        return result._replace(members=members) if members else result

    async def _judged(
        self,
        check: str,
        observable: Callable[[Sample], float | None],
        observable_label: str,
        commanded: float | None,
        apply: Callable[[], Awaitable[str | None]],
        undo: Callable[[], Awaitable[None]],
        members: dict[str, dict[str, float | None]],
        *,
        setpoint: bool,
        expect_stop: bool = False,
        expect_start: bool = False,
        commanded_unit: str = "W",
        settle: float | None = None,
        recovery: float = SETTLE,
        resumes_within: float = 0.0,
        holds: tuple[tuple[Probe, int], ...] = (),
    ) -> EffectResult:
        """Measure one setting's effect, bracketed by two readings of the same state.

        The bracket is the whole answer to a fluctuating input. Before and after
        are two estimates of the *same* undisturbed house, so requiring them to
        agree is a test of whether the sky held still, asked of the sky rather
        than of a model of it. When they disagree the run says so and claims
        nothing -- a cloud that arrived during the measurement is a reason to
        have no opinion, never a reason to fail the inverter.

        "Nothing happened" is only said of an inverter that was still running
        at the end of the window. `holds` are the words a forced command
        leaves in its registers. Given them, the battery has
        `FORCED_START_WAIT` to reach the command before the window opens, and
        "nothing happened" is also only said of a command that was still
        standing at the end of it.

        `resumes_within`, for a check that stops something: how long what
        stopped may take to come back, on top of `recovery`, before the window
        after opens. Everything is already put back by then.
        """
        blank = EffectResult(
            check=check,
            observable=observable_label,
            commanded=commanded,
            commanded_unit=commanded_unit,
            before=None,
            during=None,
            after=None,
            before_mad=None,
            during_mad=None,
            after_mad=None,
            drift=None,
            delta=None,
            ratio=None,
            verdict=INCONCLUSIVE,
            detail=None,
        )
        if self.options.dry_run:
            return blank._replace(
                verdict=SKIPPED, detail="dry run: nothing was written"
            )

        before = await self._watched_window(observable, members, "before")
        if not before:
            if self.stopped:
                return blank._replace(verdict=SKIPPED, detail=STOPPED)
            return blank._replace(detail="nothing answered before the write")
        before_mid, before_mad = median(before), mad(before)

        # Rejected here, before the write is spent. A window this unstable
        # cannot carry a verdict however carefully the rest is measured, and
        # finding that out first costs nothing but the window itself.
        if before_mad > max(STABLE_MAD_W, 0.2 * abs(before_mid)):
            self._worst(3)
            self._note(
                f"{check}: not measured -- the house moved by {before_mad:.0f} W "
                "on its own before anything was written"
            )
            return blank._replace(
                before=before_mid,
                before_mad=before_mad,
                detail="the input was already unstable",
            )

        failure = await apply()
        if failure is not None:
            # Undone even though the change failed. `apply` is several writes,
            # and one of them failing means some of the others landed -- so the
            # only safe reading of a failure here is that something may have
            # been changed. The end-of-run restore would catch it anyway; this
            # keeps the window between them from existing.
            #
            # The refusal is read **before** the undo. `undo` writes too, and
            # fails as readily as `apply` does, so reading afterwards would
            # report the exception from putting the original back while
            # claiming to describe the write that failed.
            because = self.refusals.get(self._last_refused or "", "")
            await undo()
            self._worst(3)
            detail = f"the write {failure}"
            if because:
                detail = f"{detail}: {because}"
            # Over a confirmed cable an exception response is the device's
            # answer, and the check is settled by it, as a readback's refusal
            # is. Through a dongle 0x04 settles nothing: a busy WiNet-S
            # answers it to writes it would take (wiki: busy WiNet-S), so
            # there it stays "could not tell", and auto repeat's three tries
            # end the wait (`attempts.MAX_ATTEMPTS`).
            settled = failure == REFUSED and self.direct is True
            return blank._replace(
                before=before_mid,
                before_mad=before_mad,
                detail=detail,
                verdict=REFUSED if settled else INCONCLUSIVE,
            )
        try:
            await self._wait(SETTLE if settle is None else settle)
            if holds and commanded:
                await self._await_power(observable, commanded)
            during = await self._watched_window(observable, members, "during")
            held = [(probe, word, await self._raw(probe)) for probe, word in holds]
            # Of every bracket, not only a forced one: see the end of this.
            state = await self._running_word()
        finally:
            await undo()
        await self._wait(recovery)
        if resumes_within and during and abs(median(during)) <= STOPPED_W:
            await self._await_return(observable, before_mid, resumes_within)
        after = await self._watched_window(observable, members, "after")

        if not during or not after:
            self._worst(3)
            if self.stopped:
                return blank._replace(
                    before=before_mid,
                    before_mad=before_mad,
                    verdict=SKIPPED,
                    detail=STOPPED,
                )
            return blank._replace(
                before=before_mid,
                before_mad=before_mad,
                detail="a window did not read",
            )
        during_mid, during_mad_ = median(during), mad(during)
        after_mid, after_mad_ = median(after), mad(after)
        drift = abs(after_mid - before_mid)
        delta = during_mid - before_mid
        measured = blank._replace(
            before=before_mid,
            during=during_mid,
            after=after_mid,
            before_mad=before_mad,
            during_mad=during_mad_,
            after_mad=after_mad_,
            drift=drift,
            delta=delta,
        )
        result = self._verdict(
            measured,
            check,
            observable_label,
            setpoint=setpoint,
            commanded=commanded,
            expect_stop=expect_stop,
            expect_start=expect_start,
        )
        if result.verdict != NO_EFFECT:
            return result
        if not held:
            # "Nothing happened" is an answer only from an inverter that was
            # running: one that had just been updated went from running back
            # to starting mid-run, and `NO_EFFECT` is never asked again.
            if is_running(state):
                return result
            return result._replace(
                verdict=INCONCLUSIVE,
                detail="the inverter was not seen running: its state "
                + self._state_label(state),
            )
        words = ", ".join(
            f"{probe.spec_register} read {'nothing' if read is None else read}"
            for probe, _word, read in held
        )
        if any(read is None for _probe, _word, read in held):
            # A read that failed is no evidence the command stood, and
            # `NO_EFFECT` would never be asked again.
            return result._replace(
                verdict=INCONCLUSIVE,
                detail=f"the command could not be read back: {words}",
            )
        if any(read != word for _probe, word, read in held):
            # `NO_EFFECT` is never asked again, and a command that did not
            # stand says nothing about what the inverter does with one.
            return result._replace(
                verdict=INCONCLUSIVE, detail=f"the command did not stand: {words}"
            )
        # Nor does a command given to an inverter that was not running: one that
        # had just been updated went from running back to starting mid-run.
        if not is_running(state):
            label = self._state_label(state)
            return result._replace(
                verdict=INCONCLUSIVE,
                detail=f"the inverter was not seen running: its state {label}; {words}",
            )
        return result._replace(
            detail=f"{result.detail}; at the end {words}, 13000 read {state}"
        )

    @staticmethod
    def _state_label(state: int | None) -> str:
        """Say a running state that was not Running, for a verdict's detail."""
        if state is None:
            return "could not be read"
        return f"was {RUNNING_STATES.get(state, hex(state))}"

    async def _await_power(
        self, observable: Callable[[Sample], float | None], commanded: float
    ) -> None:
        """Wait until the battery is at the commanded power, or the wait is over."""
        deadline = self.clock.monotonic() + FORCED_START_WAIT
        while self.clock.monotonic() < deadline and not self.stopped:
            value = observable(await self._sample())
            if value is not None and math.isclose(
                value, commanded, rel_tol=self.EFFECT_TOLERANCE
            ):
                return
            await self._wait(SAMPLE_INTERVAL)

    async def _await_return(
        self,
        observable: Callable[[Sample], float | None],
        before: float,
        longest: float,
    ) -> None:
        """Wait until what was stopped is back where it was, or the wait is over."""
        back = before - max(DRIFT_ABS_W, DRIFT_FRACTION * abs(before))
        deadline = self.clock.monotonic() + longest
        while self.clock.monotonic() < deadline and not self.stopped:
            value = observable(await self._sample())
            if value is not None and value >= back and value > STOPPED_W:
                return
            await self._wait(SAMPLE_INTERVAL)

    def _verdict(
        self,
        measured: EffectResult,
        check: str,
        observable_label: str,
        *,
        setpoint: bool,
        commanded: float | None,
        expect_stop: bool,
        expect_start: bool = False,
    ) -> EffectResult:
        """Decide what three windows mean, given everything already measured.

        Separated from `_bracket` because it is the part with no `await` in it:
        `_bracket` opens windows, writes, waits and puts things back, and this
        reads the numbers that came out.

        The order of the questions is the design, not an accident:

        0. **A bracketed stop, start or landing**, ahead of drift: zero between
           two windows of real power (`STOP_BRACKET_W`), a window standing
           `WINDOW_START_W` above both its neighbours, or a forced power on its
           command and `LANDING_CLEAR_W` above both, is attributable whatever
           the sky did between them.
        1. **Then drift.** Before and after are two readings of the same
           undisturbed house, and when they disagree nothing else is worth
           asking -- the change cannot be attributed to the setting. The answer
           is `INCONCLUSIVE`, never a failure.
        2. **Then the decade**, for a setpoint, because a value off by a clean
           factor of ten is a finding and must not be reported as "close
           enough" by a tolerance wide enough to swallow it.
        3. **Then obedience**, and then the inverted sign, which is a named
           result rather than a confusing failure.
        4. **`expect_stop` is its own branch** because zero has no decades:
           there is no setpoint to be off by, only whether the thing went away.
           `expect_start` is its mirror, for a schedule that starts something
           at a rate the inverter chooses: only whether it began.

        `self._worst` and `self._note` are called here rather than returned,
        which is why this is a method: the exit code and the "could not
        establish" list are properties of the run, not of one measurement.
        """
        before_mid = measured.before
        during_mid = measured.during
        after_mid_ = measured.after
        before_mad = measured.before_mad
        after_mad_ = measured.after_mad
        drift = measured.drift
        delta = measured.delta
        assert before_mid is not None and during_mid is not None
        assert before_mad is not None and after_mad_ is not None
        assert drift is not None and delta is not None

        if (
            expect_stop
            and after_mid_ is not None
            and min(before_mid, after_mid_) >= STOP_BRACKET_W
            and abs(during_mid) <= STOPPED_W
        ):
            return measured._replace(verdict=CONFIRMED)

        if (
            expect_start
            and after_mid_ is not None
            and during_mid - max(before_mid, after_mid_)
            > max(SIGNIFICANCE * max(before_mad, after_mad_), WINDOW_START_W)
        ):
            return measured._replace(verdict=CONFIRMED)

        if (
            setpoint
            and commanded
            and after_mid_ is not None
            and math.isclose(during_mid, commanded, rel_tol=self.EFFECT_TOLERANCE)
            and during_mid - max(before_mid, after_mid_)
            > max(
                SIGNIFICANCE * max(before_mad, after_mad_, measured.during_mad or 0.0),
                LANDING_CLEAR_W,
            )
        ):
            return measured._replace(verdict=CONFIRMED, ratio=during_mid / commanded)

        if drift > max(DRIFT_ABS_W, DRIFT_FRACTION * abs(before_mid)):
            self._worst(3)
            self._note(
                f"{check}: not measured -- the house was {drift:.0f} W different "
                "afterwards, so the change cannot be attributed to the setting"
            )
            return measured._replace(detail="the input drifted across the measurement")

        if (
            setpoint
            and commanded
            and before_mid >= commanded * (1 - self.EFFECT_TOLERANCE)
            and (
                not math.isclose(during_mid, commanded, rel_tol=self.EFFECT_TOLERANCE)
                or math.isclose(before_mid, commanded, rel_tol=self.EFFECT_TOLERANCE)
            )
            and abs(delta)
            <= max(SIGNIFICANCE * max(before_mad, after_mad_), EFFECT_FLOOR_W)
        ):
            # Already there before the command: a battery charging 5244 W
            # from something else under a 1250 W forced charge (measured) held
            # its 5244 W throughout, and "nothing moved" then said nothing
            # about the command -- yet `NO_EFFECT` ranks as established and is
            # never asked again. Nor does staying within the tolerance of the
            # setpoint it was already in: an MG6RL charging 537 W from PV held
            # 537 W under a 700 W forced charge (#786), which "landing" took
            # for obedience. Landing from elsewhere still confirms, and a
            # clear move still goes on to the decade and the sign below.
            self._worst(3)
            self._note(
                f"{check}: not measured -- {observable_label} was already "
                f"{before_mid:.0f} W before {commanded:.0f} W was commanded, "
                "and stayed there"
            )
            return measured._replace(detail="it was already at the commanded power")

        # A decade or a sign is something the command did: a battery idling at
        # 13 W, or discharging 1250 W into the night's load, under a 1250 W
        # forced charge the inverter ignored moved nowhere, and is "nothing
        # moved" below, which is looked at again -- not a finding that stands.
        moved = abs(delta) > max(
            SIGNIFICANCE * max(before_mad, after_mad_), EFFECT_FLOOR_W
        )
        if setpoint and commanded:
            decade = self._decade(during_mid, commanded)
            if decade is not None and decade != 1.0 and moved:
                self._worst(4)
                return measured._replace(
                    verdict=EFFECT_SCALED,
                    ratio=decade,
                    detail=f"commanded {commanded:.0f} W, measured {during_mid:.0f} W",
                )
            if math.isclose(during_mid, commanded, rel_tol=self.EFFECT_TOLERANCE):
                return measured._replace(
                    verdict=CONFIRMED, ratio=during_mid / commanded
                )
            if moved and math.isclose(
                during_mid, -commanded, rel_tol=self.EFFECT_TOLERANCE
            ):
                self._worst(4)
                return measured._replace(verdict=SIGN_INVERTED, ratio=-1.0)

        if expect_stop:
            # A check whose expected outcome is that something ceases, rather
            # than that it lands on a number. There is no setpoint to compare
            # against and no decade to be off by -- zero has no decades -- so
            # the question is only whether the quantity went away and came
            # back. `before` doubles as the significance floor: stopping a
            # charge that was never running establishes nothing. **Signed**:
            # every observable here is positive while the thing to stop runs,
            # and at gerd's on 2026-11-21 a battery *charging* 550 W read as
            # -550 W of discharge, which `abs` took for a discharge to stop and
            # the window check then reported as one the inverter ignored.
            if before_mid < STOPPED_W:
                self._worst(3)
                self._note(
                    f"{check}: not measured -- {observable_label} was "
                    f"{before_mid:.0f} W to begin with, so there was nothing to stop"
                )
                return measured._replace(detail="there was nothing to stop")
            if abs(during_mid) <= STOPPED_W:
                return measured._replace(verdict=CONFIRMED)
            self._worst(3)
            return measured._replace(
                verdict=NO_EFFECT,
                detail=f"{observable_label} carried on at {during_mid:.0f} W",
            )

        if expect_start:
            # A schedule names a time, not a power: the inverter picks the rate.
            # So the question is only whether the quantity rose clearly while
            # the setting was in place and fell back once it was put back --
            # the second half is what the drift check above has already asked.
            # A clear rise confirms whatever was running before. Only a
            # non-rise meets the floor, as a stop does: a battery already
            # charging -- from PV, often at its ceiling -- may have had no room
            # to start anything, and staying put then says nothing either way.
            # The floor is fixed, not the headroom under `battery_ceiling`:
            # that is an estimate (2835 W at mkaiser, whose window charged at
            # 4499 W), and one set too high would make a battery at its real
            # limit a `NO_EFFECT`, which is never asked again.
            if delta > max(SIGNIFICANCE * max(before_mad, after_mad_), WINDOW_START_W):
                return measured._replace(verdict=CONFIRMED)
            if before_mid >= WINDOW_START_W:
                self._worst(3)
                self._note(
                    f"{check}: not measured -- {observable_label} was already "
                    f"{before_mid:.0f} W, so there was nothing to start"
                )
                return measured._replace(detail="it was already running")
            self._worst(3)
            return measured._replace(
                verdict=NO_EFFECT,
                detail=f"{observable_label} did not start: {delta:+.0f} W",
            )

        if not moved:
            self._worst(3)
            return measured._replace(
                verdict=NO_EFFECT,
                detail="nothing moved by more than the house moves on its own",
            )
        if commanded and not setpoint:
            # A cap, not a setpoint. Obedience means the quantity came down to
            # about the cap; it cannot mean it came down *to* the cap exactly,
            # because what it was capped from is not under anybody's control.
            if math.isclose(during_mid, commanded, rel_tol=self.EFFECT_TOLERANCE):
                return measured._replace(
                    verdict=CONFIRMED, ratio=during_mid / commanded
                )
            decade = self._decade(during_mid, commanded)
            if decade is not None and decade != 1.0:
                self._worst(4)
                return measured._replace(verdict=EFFECT_SCALED, ratio=decade)
        self._worst(3)
        return measured._replace(
            detail="something changed, but not to the value that was commanded"
        )

    def _charging(self, sample: Sample) -> float | None:
        """Charge power, positive when charging.

        `battery_power` is negative while charging, which is the inverter's own
        convention and not a mistake to correct silently -- a check that flips
        the sign without saying so would report `SIGN_INVERTED` for a device
        behaving exactly as documented.
        """
        return None if sample.battery is None else -float(sample.battery)

    def _discharging(self, sample: Sample) -> float | None:
        """Discharge power, positive when discharging."""
        return None if sample.battery is None else float(sample.battery)

    def _exporting(self, sample: Sample) -> float | None:
        """Export power, positive when exporting."""
        return None if sample.export is None else float(sample.export)

    def _importing(self, sample: Sample) -> float | None:
        """Grid import power, positive when importing: 13010's export, negated."""
        return None if sample.export is None else -float(sample.export)

    def _pv(self, sample: Sample) -> float | None:
        return sample.pv

    async def _forced(
        self,
        direction: int,
        power: float,
        *,
        allow_clamp: bool = False,
        mode: int = EMS_FORCED,
    ) -> str | None:
        """Command a forced charge or discharge, power first, in EMS mode `mode`.

        The ordering is a rule, not a preference. The power register is written
        and its raw word checked **before** the command register is touched, so
        a mis-scaled power is caught while it is still only a number in a
        register -- rather than after the inverter has started acting on it.
        """
        probe = FORCED_POWER
        failure = await self._write(probe, power)
        if failure is not None:
            return failure
        raw = await self._raw(probe)
        expected = self._expected_raw(probe, power)
        if raw is None:
            return DROPPED
        self.accepted_forced_w = float(raw) * probe.spec_units_per_count
        if raw != expected:
            verdict, _ratio = classify_ratio(raw, expected)
            # A clamp is not a failure when the caller only needs *enough*
            # power rather than an exact figure. `_force_export` is that
            # caller: it wants the house exporting, and the device saying "I
            # will give you 3150 of the 3158 you asked for" is a yes.
            #
            # The decade verdicts are classified first and excluded here, so
            # this can never absorb the error the whole procedure exists to
            # find: a decade short is 90 % short, nowhere near the tolerance.
            short = expected - raw
            clamped = (
                allow_clamp
                and verdict != SCALED
                and 0 < raw < expected
                and short <= CLAMP_TOLERANCE * expected
            )
            if not clamped:
                self._note(
                    f"the forced command was not sent: register "
                    f"{probe.spec_register} holds {raw} where {expected} was "
                    f"expected ({verdict})"
                )
                return verdict
            self._note(
                f"the battery clamped the manufactured discharge: asked for "
                f"{power:.0f} W, the pack accepted {self.accepted_forced_w:.0f} W "
                f"-- its own limit moves with charge and temperature, and the "
                f"check went ahead against what it accepted"
            )
        if (failure := await self._write(EMS_MODE, mode)) is not None:
            return failure
        return await self._write(FORCED_CMD, direction)

    async def _unforce(self) -> None:
        """Stop forcing, in the order that leaves no intermediate state worth having."""
        await self._write(FORCED_CMD, FORCE_STOP)
        original = self.snapshot.values.get(EMS_MODE.field)
        if original is not None:
            await self._write(EMS_MODE, float(original))
        power = self.snapshot.values.get(FORCED_POWER.field)
        if power is not None:
            await self._write(FORCED_POWER, float(power))

    def _discharge_floor(self) -> float:
        """Return the owner's floor for a discharge (`discharge_floor`), in %."""
        values = self.snapshot.values
        return discharge_floor(
            values.get("battery_min_soc"),
            values.get("battery_reserved_soc_for_backup"),
            self._value(BACKUP_MODE.field),
        )

    def _forced_power(self) -> float | None:
        """Return the power the forced checks command: `FORCED_EFFECT_W`, clamped.

        Not `choose_probe`, which falls back from the decade window to the
        whole range once earlier probes have spent the window's values. That is
        right for a readback, where the number is only written and read, and
        wrong here, where it is *commanded*: against a 5883 W ceiling it picks
        a 5800 W forced charge, at night 5.8 kW off the grid.

        A stated constant cannot do that. It is clamped to the register's live
        bounds, so a pack too small for 1250 W gets what it can take rather than
        a refusal, and `None` when the bounds cannot hold anything at all.
        """
        probe = next(
            (row for row in self.plan if row.field == FORCED_POWER.field),
            None,
        )
        if probe is None:
            return None
        if not self._snapshotted((EMS_MODE, FORCED_CMD)):
            self._note(
                "the EMS mode or the forced command could not be read before the "
                "run, so no power was commanded"
            )
            return None
        low, high = self.snapshot.bounds[probe.field]
        if high <= 0 or high < low:
            return None
        power = min(max(FORCED_EFFECT_W, low), high)
        if power <= 0:
            return None
        if power not in self._taken:
            self._taken.append(power)
        return power

    def _under_cap(self, field: str, power: float, direction: str) -> float | None:
        """Return the power a forced `direction` may command under the house's cap.

        `battery_max_charge_power` and `battery_max_discharge_power` are the
        house's own limits, and the inverter obeys them over a forced command:
        a house that holds them at 10 W -- one does, to keep its battery idle
        -- turns a 1250 W command into nothing, and "nothing measurable
        happened" would then blame the inverter for obeying its owner. So the
        command goes under the cap where that is still measurable, and the
        check is skipped, with the cap named, where it is not. The cap is the
        snapshot's value: leg B restored it before this phase. A 0 is not a
        cap (`choosing.under_cap`, which auto repeat's need asks too).
        """
        cap = under_cap(power, self.snapshot.values.get(field))
        if cap == power:
            return power
        low, _high = self.snapshot.bounds.get(FORCED_POWER.field, [0.0, power])
        if cap < max(EFFECT_FLOOR_W, float(low)):
            self._note(
                f"no forced {direction} check: the house holds {field} at "
                f"{cap:g} W, so a forced {direction} could only show that limit"
            )
            self._worst(3)
            return None
        self._note(
            f"forced {direction} commanded at {cap:g} W rather than {power:g} W, "
            f"under the house's own {field}"
        )
        return cap

    def _snapshotted(self, probes: tuple[Probe, ...]) -> bool:
        """Whether every register a check would write has a word to go back to."""
        return all(probe.field in self.snapshot.raw for probe in probes)

    async def _nothing(self) -> str | None:
        """Change nothing: the apply of a dry run, which `_bracket` never calls."""
        return None

    async def _nothing_undone(self) -> None:
        """Undo nothing: the undo of a dry run, which `_bracket` never calls."""
