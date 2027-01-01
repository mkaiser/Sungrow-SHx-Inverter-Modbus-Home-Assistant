"""The kinds of readings check: a ratio, a counter, an event, a daily counter.

Each keeps what it saw and says what that establishes; which readings it is
given is `plausibility_relations.py` and `plausibility.checks`.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from ..hybrid_inverter.derived import RUNNING_STATES
from ..hybrid_inverter.grid_day import GRID_COUNTERS
from .verdicts import (
    DECADES,
    INCONCLUSIVE,
    MATCH,
    NO_EFFECT,
    OFF_BY,
    SCALED,
    SIGN_INVERTED,
    median,
)

Values = Mapping[str, float | None]

#: A gap between two observations longer than this breaks every integral: a
#: capability test paused polling, or Home Assistant was down, and what flowed
#: in between is not known.
MAX_GAP_S = 300.0

#: The most ratios a check keeps. The median of the last few hundred is as
#: good as the median of all, and a state kept for weeks stays small.
MAX_RATIOS = 240

#: A tracker counts as producing when its voltage is above this.
TRACKER_LIVE_V = 50.0

#: And when its current is at least this. One count of a 0.1 A register: the
#: smallest current it can express, so anything a string delivers reads at
#: least this and only an input with nothing on it reads below it. A voltage
#: alone is not evidence -- an unloaded tracker drifts above `TRACKER_LIVE_V`
#: (wiki: device-sh-rs, a tracker that answers need not carry a string).
TRACKER_LIVE_A = 0.1

#: Daylight, for the tracker check: total DC power at least this.
DAYLIGHT_W = 1000.0

#: Failures an event check keeps: enough to see a pattern in them.
MAX_FAILURES = 5

#: Notes it keeps. Fewer, because a note is one event described in full and
#: the same event recurs nightly: three nights settle what one cannot.
MAX_NOTES = 3


def reading(values: Values, name: str) -> float | None:
    """Return one reading as a number, or None where it did not read."""
    value = values.get(name)
    return None if value is None else float(value)


def readings(values: Values, *names: str) -> tuple[float, ...] | None:
    """Return every named reading, or None where one of them did not read."""
    found = tuple(reading(values, name) for name in names)
    if any(value is None for value in found):
        return None
    return tuple(value for value in found if value is not None)


def judge_ratios(
    ratios: Iterable[float], *, tolerance: float, signed: bool
) -> tuple[str, float, float | None]:
    """Return (verdict, median, factor) for a check's ratios.

    `factor` is the decade a `SCALED` verdict found, else None. `signed`
    checks may report a sign inversion; the others compare magnitudes.
    """
    middle = median(list(ratios))
    if abs(middle - 1.0) <= tolerance:
        return MATCH, middle, None
    if signed and abs(middle + 1.0) <= tolerance:
        return SIGN_INVERTED, middle, None
    for decade in DECADES:
        if abs(abs(middle) / decade - 1.0) <= tolerance:
            return SCALED, middle, decade
    return INCONCLUSIVE, middle, None


@dataclass
class Check:
    """One relation, and what the collection has seen of it."""

    name: str
    needs: str
    """What the house must be doing for an observation to count."""
    minimum: int
    """Observations before a verdict is given."""
    fields: tuple[str, ...]
    """The fields it reads; a device without one of them does not run it."""

    def observe(self, values: Values, at: datetime) -> None:
        """Take one poll's readings."""
        raise NotImplementedError

    def interrupt(self) -> None:
        """Forget the previous poll: the next one starts afresh.

        A check that compares a poll with the one before it, or integrates
        between them, must not bridge what it did not see.
        """

    def verdict(self) -> tuple[str | None, str]:
        """Return (verdict, detail); None until `minimum` is reached."""
        raise NotImplementedError

    def state(self) -> dict[str, Any]:
        """Return what has to be kept across a restart."""
        raise NotImplementedError

    def load(self, state: Mapping[str, Any]) -> None:
        """Take a kept state back."""
        raise NotImplementedError


@dataclass
class RatioCheck(Check):
    """Two expressions of one quantity, compared at every poll.

    `compute` returns (left, right), or None when an input is missing; the
    ratio left/right is kept when |right| is at least `floor`, where noise
    no longer dominates it.
    """

    compute: Callable[[Values], tuple[float, float] | None] = lambda _v: None
    floor: float = 300.0
    tolerance: float = 0.15
    signed: bool = False
    ratios: list[float] = field(default_factory=list)

    def observe(self, values: Values, at: datetime) -> None:
        """Keep left/right when right stands clear of the floor."""
        pair = self.compute(values)
        if pair is None:
            return
        left, right = pair
        if abs(right) < self.floor:
            return
        ratio = left / right
        self.ratios.append(ratio if self.signed else abs(ratio))
        del self.ratios[:-MAX_RATIOS]

    def verdict(self) -> tuple[str | None, str]:
        """Judge the median ratio once there are enough."""
        if len(self.ratios) < self.minimum:
            return None, f"{len(self.ratios)} of {self.minimum} observations"
        verdict, middle, factor = judge_ratios(
            self.ratios, tolerance=self.tolerance, signed=self.signed
        )
        detail = f"median ratio {middle:.3f} over {len(self.ratios)} observations"
        if factor is not None:
            detail += f", a factor of {factor:g}"
        return verdict, detail

    def state(self) -> dict[str, Any]:
        """Return the ratios kept."""
        return {"ratios": [round(r, 5) for r in self.ratios]}

    def load(self, state: Mapping[str, Any]) -> None:
        """Take kept ratios back."""
        self.ratios = [float(r) for r in state.get("ratios") or []][-MAX_RATIOS:]


@dataclass
class CounterCheck(Check):
    """An energy counter against what should have filled it.

    `counter` is a counter field in kWh at 0.1 kWh resolution. Its rise is
    compared with `rate`: a power in W integrated over time
    (`integrate=True`), or another counter's rise (`integrate=False`). The
    trail starts at a step of the counter, so its quantisation costs nothing
    at the start, and closes once it has risen `step` kWh; the ratio of the
    other side to the counter's rise is kept. A gap, a missing value or a
    counter that falls (the midnight reset) starts the trail again.
    """

    counter: str = ""
    rate: Callable[[Values], float | None] = lambda _v: None
    integrate: bool = True
    step: float = 1.0
    tolerance: float = 0.2
    ratios: list[float] = field(default_factory=list)
    _previous: float | None = None
    _base: float | None = None
    _other: float = 0.0
    _last_at: float | None = None
    _last_rate: float | None = None

    def _restart(self) -> None:
        self._base = None
        self._other = 0.0

    def interrupt(self) -> None:
        """Close the trail; the next poll is the first again."""
        self._last_at = None
        self._restart()

    def observe(self, values: Values, at: datetime) -> None:
        """Advance the trail by one poll."""
        now = at.timestamp()
        count = reading(values, self.counter)
        rate = self.rate(values)
        gap = self._last_at is None or now - self._last_at > MAX_GAP_S
        previous, self._previous = self._previous, count
        last_at, self._last_at = self._last_at, now
        last_rate, self._last_rate = self._last_rate, rate
        if count is None or rate is None or gap or previous is None:
            self._restart()
            return
        if count < previous:
            self._restart()
            return
        if self._base is None:
            if count > previous:
                # The counter just stepped: a trail starting here owes
                # nothing to its resolution.
                self._base = count
                self._other = rate if not self.integrate else 0.0
            return
        if self.integrate:
            assert last_at is not None and last_rate is not None
            hours = (now - last_at) / 3600.0
            self._other += (max(rate, 0.0) + max(last_rate, 0.0)) / 2 * hours / 1000.0
        risen = count - self._base
        if risen < self.step:
            return
        other = self._other if self.integrate else rate - self._other
        if other > 0:
            self.ratios.append(other / risen)
            del self.ratios[:-MAX_RATIOS]
        self._base = count
        self._other = 0.0 if self.integrate else rate

    def verdict(self) -> tuple[str | None, str]:
        """Judge the median of the closed trails."""
        if len(self.ratios) < self.minimum:
            return (
                None,
                f"{len(self.ratios)} of {self.minimum} trails of {self.step:g} kWh",
            )
        verdict, middle, factor = judge_ratios(
            self.ratios, tolerance=self.tolerance, signed=False
        )
        detail = f"median ratio {middle:.3f} over {len(self.ratios)} trails"
        if factor is not None:
            detail += f", a factor of {factor:g}"
        return verdict, detail

    def state(self) -> dict[str, Any]:
        """Return the closed trails; an open trail is not worth keeping."""
        return {"ratios": [round(r, 5) for r in self.ratios]}

    def load(self, state: Mapping[str, Any]) -> None:
        """Take kept trails back."""
        self.ratios = [float(r) for r in state.get("ratios") or []][-MAX_RATIOS:]


@dataclass
class EventCheck(Check):
    """Something that must or must not happen, counted as it does.

    `judge` sees the previous and the current readings and returns True (a
    pass), False (a failure, with a sentence) or None (nothing to judge).
    One failure decides the verdict: these are rules, not ratios.
    """

    judge: Callable[[Values, Values, datetime], tuple[bool, str] | None] = (
        lambda _p, _c, _a: None
    )
    failure: str = OFF_BY
    passes: int = 0
    failures: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    """Sentences a *passing* judgement left: what the event looked like.

    A pass is usually silent, and most judges return an empty sentence for
    one. A judge that is also measuring something -- how a device resets its
    daily counters, say -- says it here, and it is kept and reported whatever
    the verdict turns out to be.
    """
    _previous: dict[str, float | None] | None = None
    _last_at: float | None = None

    def interrupt(self) -> None:
        """Judge no step across what was not seen."""
        self._previous = None
        self._last_at = None

    def observe(self, values: Values, at: datetime) -> None:
        """Judge the step from the previous poll to this one."""
        now = at.timestamp()
        previous = self._previous
        gap = self._last_at is None or now - self._last_at > MAX_GAP_S
        self._previous = {name: reading(values, name) for name in self.fields}
        self._last_at = now
        if previous is None or gap:
            return
        judged = self.judge(previous, values, at)
        if judged is None:
            return
        ok, sentence = judged
        if ok:
            self.passes += 1
            if sentence and sentence not in self.notes:
                self.notes.append(sentence)
                del self.notes[:-MAX_NOTES]
        elif sentence not in self.failures:
            self.failures.append(sentence)
            del self.failures[:-MAX_FAILURES]

    def verdict(self) -> tuple[str | None, str]:
        """Return a failure, or a pass once enough events agree."""
        if self.failures:
            return self.failure, self._detail("; ".join(self.failures))
        if self.passes < self.minimum:
            return None, self._detail(f"{self.passes} of {self.minimum} events")
        return MATCH, self._detail(f"{self.passes} events, none against")

    def _detail(self, said: str) -> str:
        """Put the kept notes behind the verdict's own sentence.

        Behind every verdict, failures included: a note is a measurement of
        the event, not an argument about it, and a check that has failed is
        where one is most worth reading.
        """
        return "; ".join([said, *self.notes])

    def state(self) -> dict[str, Any]:
        """Return the counts, the failures and the notes."""
        return {
            "passes": self.passes,
            "failures": list(self.failures),
            "notes": list(self.notes),
        }

    def load(self, state: Mapping[str, Any]) -> None:
        """Take kept counts back."""
        self.passes = int(state.get("passes") or 0)
        self.failures = [str(f) for f in state.get("failures") or []]
        self.notes = [str(n) for n in state.get("notes") or []]


#: How far a lifetime counter must rise, in kWh, with its daily counter not
#: moving at all, before the daily one is called stuck. Ten of the daily
#: counter's 0.1 kWh steps: a total on a coarser step still rises 1 kWh only
#: when the daily one should have moved ten times.
STUCK_KWH = 1.0


@dataclass
class DailyKeepsUp(Check):
    """A daily counter moves when its lifetime counter does.

    The pair checks (`total_X against daily_X`) only start a trail when the
    daily counter steps, so a daily counter that stands still is invisible to
    them -- and standing still is the fault #797 reports: daily import at 0
    through a night on the grid while the total climbed. Each pair keeps a
    base; the daily counter moving is a pass, the lifetime one rising
    `STUCK_KWH` past it with the daily one unmoved is a failure, and a gap,
    a missing value or the daily counter's midnight fall starts it again.

    It judges the registers, so it stays failed where the value shown is right:
    the day's import and export are counted from the total once their register
    falls behind (`hybrid_inverter.grid_day`), and the detail says so.
    """

    pairs: tuple[tuple[str, str], ...] = ()
    passes: int = 0
    failures: list[str] = field(default_factory=list)
    _bases: dict[str, tuple[float, float]] = field(default_factory=dict)
    _last_at: float | None = None

    def interrupt(self) -> None:
        """Start every pair's base again at the next poll."""
        self._last_at = None

    def observe(self, values: Values, at: datetime) -> None:
        """Advance every pair by one poll."""
        now = at.timestamp()
        gap = self._last_at is None or now - self._last_at > MAX_GAP_S
        self._last_at = now
        for daily, total in self.pairs:
            day, life = reading(values, daily), reading(values, total)
            base = None if gap else self._bases.get(daily)
            if day is None or life is None:
                self._bases.pop(daily, None)
                continue
            if base is None or day < base[0] or life < base[1]:
                self._bases[daily] = (day, life)
                continue
            if day > base[0]:
                self.passes += 1
                self._bases[daily] = (day, life)
            elif life - base[1] >= STUCK_KWH:
                sentence = (
                    f"{daily} stood at {day:g} kWh while {total} rose "
                    f"{life - base[1]:.1f} kWh, to {at:%H:%M}"
                )
                if sentence not in self.failures:
                    self.failures.append(sentence)
                    del self.failures[:-MAX_FAILURES]
                self._bases[daily] = (day, life)

    def verdict(self) -> tuple[str | None, str]:
        """Name a stuck counter; match once enough moves came without one."""
        if self.failures:
            detail = "; ".join(self.failures)
            if handled := [
                name
                for name in GRID_COUNTERS
                if any(line.startswith(f"{name} ") for line in self.failures)
            ]:
                detail += (
                    f". This is the inverter's own counter: {' and '.join(handled)}"
                    " is shown counted from the total once it falls behind"
                )
            return OFF_BY, detail
        if self.passes < self.minimum:
            return None, f"{self.passes} of {self.minimum} moves"
        return MATCH, f"{self.passes} moves, none stuck"

    def state(self) -> dict[str, Any]:
        """Return the counts and the failures; the open bases are not kept."""
        return {"passes": self.passes, "failures": list(self.failures)}

    def load(self, state: Mapping[str, Any]) -> None:
        """Take kept counts back."""
        self.passes = int(state.get("passes") or 0)
        self.failures = [str(f) for f in state.get("failures") or []]


@dataclass
class RunningStates(Check):
    """Every running-state code seen, and how often; an unknown one is a finding."""

    seen: dict[str, int] = field(default_factory=dict)

    def observe(self, values: Values, at: datetime) -> None:
        """Count this poll's code."""
        word = reading(values, "running_state_raw")
        if word is None:
            return
        key = f"0x{int(word):04X}"
        self.seen[key] = self.seen.get(key, 0) + 1

    def verdict(self) -> tuple[str | None, str]:
        """Unknown codes are named; known ones listed with their counts."""
        unknown = [code for code in self.seen if int(code, 16) not in RUNNING_STATES]
        listing = ", ".join(
            f"{code} {RUNNING_STATES.get(int(code, 16), 'unknown')}: {count}"
            for code, count in sorted(self.seen.items())
        )
        if unknown:
            return OFF_BY, f"codes not in the table: {', '.join(unknown)} ({listing})"
        if sum(self.seen.values()) < self.minimum:
            return None, listing or "nothing seen yet"
        return MATCH, listing

    def state(self) -> dict[str, Any]:
        """Return the codes and their counts."""
        return {"seen": dict(self.seen)}

    def load(self, state: Mapping[str, Any]) -> None:
        """Take kept counts back."""
        self.seen = {str(k): int(v) for k, v in (state.get("seen") or {}).items()}


@dataclass
class TrackerCheck(Check):
    """Whether a third or fourth tracker carries a string, seen in daylight.

    The capability grants the tracker on a voltage that is not `0xFFFF`, and
    a tracker with nothing on it reads 0 at night like a real one does. In
    full daylight a real one does not -- **but a voltage alone does not
    settle it**: at Maximo101's SH10RS `mppt4` is a floating input reading
    39.5 V to 53.6 V with 0.0 A, at 3.8 kW of PV and at 10.5 kW alike, while
    the other three trackers account for `total_dc_power` to within 1 %. So
    it asks for current with the voltage, and a voltage with no current is
    what an empty input looks like.

    **Where the current does not answer** the old rule stands, named in the
    sentence: a model that reports no tracker current must not have every
    tracker turned inconclusive. That is why the current is not in `fields`,
    which is what decides whether a check applies to a device at all.

    The counts are asymmetric on purpose. One daylight poll with a voltage
    *and* current settles *matched*, for ever and whatever came before, so a
    string shaded for half an hour is not written off; it takes `minimum`
    polls of a voltage with no current to say there is nothing on it, and
    even that answer gives way to the first poll that carries current.
    """

    tracker: str = ""
    live: int = 0
    #: A voltage above the threshold with no current behind it.
    idle: int = 0
    #: A voltage, and no current reading to judge it by: the old rule's polls.
    unmeasured: int = 0
    dark: int = 0

    def observe(self, values: Values, at: datetime) -> None:
        """Sort each daylight poll by what the tracker reads."""
        voltage = reading(values, f"{self.tracker}_voltage")
        dc = reading(values, "total_dc_power")
        if voltage is None or dc is None or dc < DAYLIGHT_W:
            return
        if voltage < TRACKER_LIVE_V:
            self.dark += 1
            return
        current = reading(values, f"{self.tracker}_current")
        if current is None:
            self.unmeasured += 1
        elif abs(current) >= TRACKER_LIVE_A:
            self.live += 1
        else:
            self.idle += 1

    def verdict(self) -> tuple[str | None, str]:
        """Present once it has carried current; absent on a daylight without."""
        if self.live:
            return MATCH, f"{self.live} daylight polls with a voltage and current"
        if self.idle >= self.minimum:
            return (
                NO_EFFECT,
                f"a voltage but under {TRACKER_LIVE_A} A in {self.idle} daylight "
                "polls: no string on it",
            )
        if self.unmeasured and not self.idle:
            return (
                MATCH,
                f"{self.unmeasured} daylight polls with a voltage; no "
                f"{self.tracker} current is reported, so the voltage decides",
            )
        if self.dark >= self.minimum and not self.idle:
            return NO_EFFECT, f"0 V in {self.dark} daylight polls: no string on it"
        counted = self.live + self.idle + self.unmeasured + self.dark
        return None, f"{counted} of {self.minimum} daylight polls"

    def state(self) -> dict[str, Any]:
        """Return the counts."""
        return {
            "live": self.live,
            "idle": self.idle,
            "unmeasured": self.unmeasured,
            "dark": self.dark,
        }

    def load(self, state: Mapping[str, Any]) -> None:
        """Take kept counts back."""
        self.live = int(state.get("live") or 0)
        self.idle = int(state.get("idle") or 0)
        self.unmeasured = int(state.get("unmeasured") or 0)
        self.dark = int(state.get("dark") or 0)
