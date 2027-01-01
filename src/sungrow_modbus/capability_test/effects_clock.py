"""Leg C of the inverter's clock: move it a minute, watch it run on, put it back."""

from __future__ import annotations

from datetime import UTC, datetime

from ..hybrid_inverter.capabilities import Capability
from .clock_steps import CLOCK_OFFSET
from .effects_bracket import BracketSteps
from .records import EffectResult
from .thresholds import CLOCK_SHIFT_S, CLOCK_TOLERANCE_S, CLOCK_WATCH_S
from .verdicts import CONFIRMED, INCONCLUSIVE, NO_EFFECT, REFUSED, SKIPPED, STOPPED

#: The check's name, as the ledger, the unlock and the coverage know it.
CHECK = "inverter clock"


class ClockEffect(BracketSteps):
    """Write 5000-5005 and judge it by the clock running on from there."""

    async def _clock_effect(self) -> list[EffectResult]:
        """Set the clock a minute ahead, read it twice, and set it back.

        Two readings some seconds apart, because six words read back once
        prove only that they were stored: a clock that was set runs on. The
        offset to this machine's clock is what is compared, so the time the
        check takes is no part of it, and the restore gives the offset back,
        not the old time (`clock_steps`).

        Not in the hour either side of the inverter's midnight, where a moved
        clock would start or repeat a day and its counters. Needs leave
        (`Options.clock`).
        """
        if self._skips(CHECK) or not self.options.clock:
            return []
        if Capability.CLOCK not in self.capabilities:
            return []
        original = await self._clock_offset()
        if original is None:
            self._note("no inverter clock check: the clock did not read")
            return []
        hour = datetime.fromtimestamp(self.wall_time() + original, UTC).hour
        if not 1 <= hour < 23:
            self._note(
                "no inverter clock check: the inverter's clock is within an hour "
                "of midnight, where moving it could count a day twice"
            )
            return []
        if self._expired("effect"):
            return []
        self._step(CHECK)
        if self.options.dry_run:
            return [_result(SKIPPED, "dry run: nothing was written")]

        self.snapshot.values[CLOCK_OFFSET] = original
        failure = await self._write_clock(original + CLOCK_SHIFT_S)
        shifts: list[float] = []
        if failure is None:
            for wait in (self.WRITE_SETTLE, CLOCK_WATCH_S):
                await self._wait(wait)
                if self.stopped:
                    break
                now = await self._clock_offset()
                if now is not None:
                    shifts.append(now - original)
        # At once, whatever came of the write: a lost or refused one may have
        # landed. The run's own restore follows, and tries again if this failed.
        await self._restore_clock(self.snapshot)
        if self.stopped and failure is None and len(shifts) < 2:
            return [_result(SKIPPED, STOPPED)]
        verdict, detail = self._clock_verdict(failure, shifts)
        if verdict == INCONCLUSIVE:
            self._worst(3)
        return [_result(verdict, detail, shifts[-1] if shifts else None)]

    def _clock_verdict(
        self, failure: str | None, shifts: list[float]
    ) -> tuple[str, str]:
        """Judge what the clock did by the two offsets read after the write."""
        if failure is not None:
            because = self.refusals.get(CLOCK_OFFSET)
            detail = f"the write of 5000-5005 {failure}" + (
                f": {because}" if because else ""
            )
            settled = failure == REFUSED and self.direct is True
            return REFUSED if settled else INCONCLUSIVE, detail
        if len(shifts) < 2:
            return INCONCLUSIVE, "the clock did not read twice after the write"
        if all(abs(shift - CLOCK_SHIFT_S) <= CLOCK_TOLERANCE_S for shift in shifts):
            return CONFIRMED, (
                f"the clock moved {shifts[0]:.0f} s and ran on for "
                f"{CLOCK_WATCH_S:.0f} s from there"
            )
        if all(abs(shift) <= CLOCK_TOLERANCE_S for shift in shifts):
            if self.direct is True:
                return NO_EFFECT, "the clock took the write and did not move"
            return INCONCLUSIVE, (
                "the clock read as before, but this link may answer from a cache"
            )
        return INCONCLUSIVE, (
            "the clock moved "
            + " s, then ".join(f"{shift:.0f}" for shift in shifts)
            + f" s, where {CLOCK_SHIFT_S:.0f} s was written: it stood still, or "
            "something else set it"
        )


def _result(verdict: str, detail: str, during: float | None = None) -> EffectResult:
    """Report the clock check: how far the clock moved, in seconds."""
    return EffectResult(
        check=CHECK,
        observable="how far the inverter's clock moved",
        commanded=CLOCK_SHIFT_S,
        commanded_unit="s",
        before=None,
        during=None if during is None else round(during, 1),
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
