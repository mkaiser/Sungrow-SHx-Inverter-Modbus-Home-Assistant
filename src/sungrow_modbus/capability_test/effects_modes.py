"""Leg C of what the inverter does by itself: waking, and ending a charge."""

from __future__ import annotations

import logging

from .effects_bracket import BracketSteps
from .probes import (
    EMS_CONTROLLED,
    EMS_EXTERNAL,
    EMS_HEARTBEAT,
    EMS_MODE,
    FORCE_CHARGE,
    FORCED_CMD,
    FORCED_STARTUP,
    FORCED_STARTUP_LAST_READ,
    FORCED_STARTUP_OFF,
    FORCED_STARTUP_ON,
    FORCED_STARTUP_SLEEP,
    FORCED_STARTUP_WAKE,
)
from .records import EffectResult
from .states import RUNNING_STATES_STOPPED, is_running, is_starting
from .thresholds import (
    EMS_HEARTBEAT_DEFAULT_S,
    EMS_HEARTBEAT_HELD_S,
    EMS_HEARTBEAT_S,
    EMS_HEARTBEAT_WATCH_S,
    SAMPLE_INTERVAL,
    SETTLE,
    SOC_CHARGE_CEILING,
)
from .verdicts import (
    CONFIRMED,
    INCONCLUSIVE,
    NO_EFFECT,
    REFUSED,
    SKIPPED,
    STOPPED,
    mad,
    median,
)

_LOGGER = logging.getLogger(__name__)


class ModeSteps(BracketSteps):
    """Watch the inverter's own state change: low-SoC standby, the EMS heartbeat."""

    async def _forced_startup_effect(self) -> list[EffectResult]:
        """Wake an inverter in low-SoC standby through register 13017.

        The whole of the forced startup mode: preflight has already refused
        anything but standby with the battery at its minimum and no PV. Write
        0xAA and watch the running state, through Starting, reach Running;
        then write 0x55 and watch it go back to standby. The restore puts the
        register back afterwards. Judged by the running state alone, which no
        dongle caches.
        """
        if FORCED_STARTUP.field not in self.snapshot.raw:
            return []
        self._step("forced startup under low SoC")
        before = await self._running_word()
        if self.options.dry_run:
            # Nothing is written, so there is no wake to wait 20 minutes for.
            return [
                self._state_result(
                    before, None, None, None, SKIPPED, "dry run: nothing was written"
                )
            ]
        detail: list[str] = []
        failure = await self._write(FORCED_STARTUP, FORCED_STARTUP_ON)
        if failure is not None:
            # As `_bracket` judges a failed write: a refusal over a confirmed
            # cable is the device's answer, anything else settles nothing.
            settled = failure == REFUSED and self.direct is True
            return [
                self._state_result(
                    before,
                    None,
                    None,
                    None,
                    REFUSED if settled else INCONCLUSIVE,
                    f"0xAA was {failure}",
                )
            ]
        # When each running state was read, in seconds after 0xAA: a lost
        # read is none, and the wait may end on a run of them.
        written = self.clock.monotonic()
        seen: list[float] = []

        def woke(word: int) -> bool:
            seen.append(self.clock.monotonic() - written)
            return is_starting(word) or is_running(word)

        starting, _word, _ = await self._await_state(
            FORCED_STARTUP_WAKE, woke, check=True
        )
        # One deadline for the whole wake: an inverter that never left standby
        # has already had it, and is not given a second one to reach Running.
        running, during = None, None
        if starting is not None:
            running, during, _ = await self._await_state(
                FORCED_STARTUP_WAKE - starting, is_running, check=True
            )
        if starting is not None:
            detail.append(f"left standby after {starting:.0f} s")
        if running is None:
            await self._write(FORCED_STARTUP, FORCED_STARTUP_OFF)
            if self.stopped:
                return [self._state_result(before, None, None, None, SKIPPED, STOPPED)]
            # Still in standby is an answer only if the state was read to the
            # end of the wait: a wake watched through lost reads saw nothing
            # either way, and one read before they began saw only its start.
            to_the_end = bool(seen) and (
                FORCED_STARTUP_WAKE - seen[-1] <= FORCED_STARTUP_LAST_READ
            )
            verdict = NO_EFFECT if starting is None and to_the_end else INCONCLUSIVE
            if starting is not None:
                detail.append(f"not running {FORCED_STARTUP_WAKE:.0f} s after 0xAA")
            elif to_the_end:
                detail.append(
                    f"still in standby {FORCED_STARTUP_WAKE:.0f} s after 0xAA"
                )
            elif seen:
                detail.append(
                    f"in standby when last read, {seen[-1]:.0f} s after 0xAA, and "
                    f"not read again in the {FORCED_STARTUP_WAKE:.0f} s of the wait"
                )
            else:
                detail.append(
                    f"no running state read in the {FORCED_STARTUP_WAKE:.0f} s "
                    "after 0xAA"
                )
            return [
                self._state_result(
                    before, during, None, starting, verdict, "; ".join(detail)
                )
            ]
        awake = (starting or 0.0) + running
        detail.append(f"running after {awake:.0f} s")
        failure = await self._write(FORCED_STARTUP, FORCED_STARTUP_OFF)
        if failure is not None:
            detail.append(f"0x55 was {failure}")
            return [
                self._state_result(
                    before, during, None, awake, INCONCLUSIVE, "; ".join(detail)
                )
            ]
        asleep, after, _ = await self._await_state(
            FORCED_STARTUP_SLEEP,
            lambda word: word in RUNNING_STATES_STOPPED,
            check=True,
        )
        if asleep is None and self.stopped:
            return [self._state_result(before, during, None, awake, SKIPPED, STOPPED)]
        if asleep is None:
            detail.append(f"still awake {FORCED_STARTUP_SLEEP:.0f} s after 0x55")
            verdict = INCONCLUSIVE
        else:
            detail.append(f"back in standby {asleep:.0f} s after 0x55")
            verdict = CONFIRMED
        return [
            self._state_result(
                before,
                during,
                after,
                awake,
                verdict,
                "; ".join(detail),
            )
        ]

    def _state_result(
        self,
        before: int | None,
        during: int | None,
        after: int | None,
        seconds: float | None,
        verdict: str,
        detail: str,
    ) -> EffectResult:
        """Report the forced startup check: running-state words, and the wait."""
        return EffectResult(
            check="forced startup under low SoC",
            observable="running state word",
            commanded=float(FORCED_STARTUP_ON),
            commanded_unit="",
            before=None if before is None else float(before),
            during=None if during is None else float(during),
            after=None if after is None else float(after),
            before_mad=None,
            during_mad=None,
            after_mad=None,
            drift=None,
            delta=seconds,
            ratio=None,
            verdict=verdict,
            detail=detail,
        )

    # -- the External EMS heartbeat -------------------------------------------

    async def _ems_heartbeat_effect(self) -> list[EffectResult]:
        """Charge under External EMS and watch register 13080 end the charge.

        13080 counts down the seconds until the inverter leaves External EMS
        and drops the charge command by itself, so it is judged by when a
        charge ends that nothing here stopped. Entering the mode starts the
        count at the inverter's own 20 s; the check writes 40. A charge that
        ran past the 20 and then ended was held by the word written; one that
        ended at 20 s was not, and one that never ended has no heartbeat.

        By battery power, because a readback of a countdown proves nothing
        and a dongle's is stale. Over a cable the EMS mode is read as well:
        the inverter has to have left External EMS, or something else (the
        pack's own limit) ended the charge.

        The charge is stopped and the EMS mode put back whatever happened,
        and the ordinary restore follows; 13080 itself is never put back
        (`EMS_HEARTBEAT`). Needs leave (`Options.ems_heartbeat`).
        """
        if self._skips("EMS heartbeat"):
            return []
        if not self.options.ems_heartbeat:
            return []
        power = self._forced_power()
        if power is None:
            self._note(
                "no EMS heartbeat check: the forced charge power could not be "
                "resolved, so no charge could be commanded for it to end"
            )
            return []
        if not self._snapshotted((EMS_MODE, FORCED_CMD)):
            self._note(
                "no EMS heartbeat check: the EMS mode or the charge command "
                "could not be read before the run"
            )
            return []
        if self.snapshot.raw[EMS_MODE.field] in EMS_CONTROLLED:
            self._note(
                "no EMS heartbeat check: the inverter is in External EMS or VPP, "
                "so another controller is running it on this heartbeat"
            )
            return []
        if await self._raw(EMS_HEARTBEAT) is None:
            self._note("no EMS heartbeat check: register 13080 did not answer")
            return []
        charge = self._under_cap("battery_max_charge_power", power, "charge")
        if charge is None:
            return []
        soc = self.conditions.get("soc_percent")
        if soc is None or float(soc) >= SOC_CHARGE_CEILING:
            self._note(
                "no EMS heartbeat check: "
                + (
                    "the battery's state of charge did not read"
                    if soc is None
                    else "the battery is too full for a forced charge"
                )
            )
            return []
        if self._expired("effect"):
            return []
        self._step("EMS heartbeat")
        if self.options.dry_run:
            return [self._heartbeat_result(SKIPPED, "dry run: nothing was written", [])]
        before = await self._window(self._charging)
        if self.stopped:
            return []
        if not before:
            self._worst(3)
            return [
                self._heartbeat_result(
                    INCONCLUSIVE, "nothing answered before the write", []
                )
            ]
        if median(before) > charge / 2:
            self._note(
                "no EMS heartbeat check: the battery is charging already, at "
                f"{median(before):.0f} W, so the end of a {charge:.0f} W charge "
                "could not be told from it"
            )
            return []
        try:
            result = await self._heartbeat_watch(before, charge)
        finally:
            await self._unforce()
        if result.verdict == INCONCLUSIVE:
            self._worst(3)
        return [result]

    async def _heartbeat_watch(
        self, before: list[float], charge: float
    ) -> EffectResult:
        """Start the charge, write the heartbeat, and time the charge's end."""
        failure = await self._forced(FORCE_CHARGE, charge, mode=EMS_EXTERNAL)
        if failure is not None:
            return self._heartbeat_result(
                INCONCLUSIVE, f"the charge under External EMS {failure}", before
            )
        failure = await self._write(EMS_HEARTBEAT, EMS_HEARTBEAT_S)
        if failure is not None:
            # As `_bracket` judges a failed write: a refusal over a confirmed
            # cable is the device's answer, anything else settles nothing.
            because = self.refusals.get(EMS_HEARTBEAT.field)
            return self._heartbeat_result(
                REFUSED if failure == REFUSED and self.direct is True else INCONCLUSIVE,
                f"the write of 13080 {failure}" + (f": {because}" if because else ""),
                before,
            )
        # Counted from after the write, which is later than the default's own
        # start: a charge on the default can only end sooner by this clock.
        started = self.clock.monotonic()
        base = median(before)
        line = base + ((self.accepted_forced_w or charge) - base) / 2
        during: list[float] = []
        after: list[tuple[float, float]] = []
        held: float | None = None
        last = 0.0
        # Two samples under the line end it, so one odd reading does not.
        while len(after) < 2 and last < EMS_HEARTBEAT_WATCH_S:
            if self.stopped:
                return self._heartbeat_result(SKIPPED, STOPPED, before)
            sample = await self._sample()
            last = self.clock.monotonic() - started
            value = self._charging(sample)
            if value is not None and value >= line:
                held = last
                during.append(value)
                after = []
            elif value is not None and held is not None:
                after.append((last, value))
            await self._wait(SAMPLE_INTERVAL)
        verdict, detail = await self._heartbeat_verdict(
            held, [at for at, _ in after], last
        )
        return self._heartbeat_result(
            verdict, detail, before, during, [value for _, value in after]
        )

    async def _heartbeat_verdict(
        self, held: float | None, over: list[float], last: float
    ) -> tuple[str, str]:
        """Judge when the charge was last seen running and first seen over.

        `held` is the last sample that saw it and `over` the samples after it
        that did not, two for an end. Between them nothing was read, so a gap
        across `EMS_HEARTBEAT_HELD_S` settles nothing.
        """
        if held is None:
            return INCONCLUSIVE, (
                f"no charge was seen in the {last:.0f} s after it was commanded "
                "under External EMS"
            )
        if len(over) < 2:
            if over or last - held > 2 * SAMPLE_INTERVAL + SETTLE:
                return INCONCLUSIVE, (
                    f"the charge was last seen {held:.0f} s after the write, and "
                    "its end could not be read"
                )
            return NO_EFFECT, (
                f"still charging {held:.0f} s after {EMS_HEARTBEAT_S} s was "
                "written: the heartbeat did not end it"
            )
        ended = over[0]
        detail = f"the charge ended by itself between {held:.0f} and {ended:.0f} s"
        if self.direct is True:
            mode = await self._raw(EMS_MODE)
            if mode is None:
                return INCONCLUSIVE, f"{detail}; the EMS mode did not read after it"
            if mode == EMS_EXTERNAL:
                return INCONCLUSIVE, (
                    f"{detail}, but the inverter was still in External EMS, so "
                    "something other than the heartbeat ended it"
                )
            detail += f", and the inverter had set its EMS mode to {mode}"
        if held >= EMS_HEARTBEAT_HELD_S:
            return CONFIRMED, f"{detail}, with {EMS_HEARTBEAT_S} s written"
        if ended <= EMS_HEARTBEAT_HELD_S:
            return NO_EFFECT, (
                f"{detail}: the inverter's own {EMS_HEARTBEAT_DEFAULT_S} s, not "
                f"the {EMS_HEARTBEAT_S} s written"
            )
        return INCONCLUSIVE, (
            f"{detail}, too wide apart to tell {EMS_HEARTBEAT_S} s from the "
            f"inverter's own {EMS_HEARTBEAT_DEFAULT_S} s"
        )

    def _heartbeat_result(
        self,
        verdict: str,
        detail: str,
        before: list[float],
        during: list[float] | None = None,
        after: list[float] | None = None,
    ) -> EffectResult:
        """Report the heartbeat check: charge power, and the seconds in `detail`."""
        return EffectResult(
            check="EMS heartbeat",
            observable="battery charge power",
            commanded=float(EMS_HEARTBEAT_S),
            commanded_unit="s",
            before=median(before) if before else None,
            during=median(during) if during else None,
            after=median(after) if after else None,
            before_mad=mad(before) if before else None,
            during_mad=mad(during) if during else None,
            after_mad=mad(after) if after else None,
            drift=None,
            delta=None,
            ratio=None,
            verdict=verdict,
            detail=detail,
        )
