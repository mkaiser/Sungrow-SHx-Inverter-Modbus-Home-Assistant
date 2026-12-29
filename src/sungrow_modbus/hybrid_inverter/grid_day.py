"""The day's grid import and export, where the daily registers fall behind.

Some inverters keep 13036 (daily import) and 13045 (daily export) at 0 while
the lifetime totals beside them count, and some let them stand at any value
for hours and move on short of what was missed (wiki:
`entities/device-sh-t.md`, *The export counters*). Nothing in one reading
tells that, so the two are watched: a daily register that rises by less than
half of what its total does, over a kWh, has fallen behind, and from then on
the day is the total now less the total when the day began. A register that
moves again has not made up what it missed, so it is believed again only after
a day in which it kept up.

A register can also run ahead, rising through a night without export while its
total stands. That is no credit for the hours it then stands still, so the
comparison starts again from there. It is not replaced for that alone: where
the total is the one that does not count, the register is all there is.

The day is the inverter's, not the host's: the other daily counters begin again
by its clock, and a consumption computed from both must not see two midnights.

Plain arithmetic over (time, day, counters), like `daily_cycle` next door: no
Home Assistant and no clock of its own.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import asdict, dataclass, fields
from datetime import UTC, datetime
from typing import Any

#: Each daily register that can fall behind, and the total beside it.
GRID_COUNTERS: dict[str, str] = {
    "daily_imported_energy": "total_imported_energy",
    "daily_exported_energy": "total_exported_energy",
}

#: What a total has to rise, in kWh, before its daily register is judged by it:
#: ten of the register's steps, as the plausibility check asks.
_RISE = 1.0
#: How many readings in a row have to say so, or have to stay implausible
#: before they are believed: one of them alone may be a misread.
_READINGS = 3
#: A total read this long before midnight, in seconds, still is midnight's.
_MAX_GAP = 600.0
#: More than any house trades between two polls, in kWh.
_JUMP = 50.0
_STEP = 0.05
#: A daily register this far ahead of its total, in kWh, counted what the total
#: did not: more than the two rounding apart.
_LEAD = 0.3


@dataclass
class _Counter:
    """One daily register, watched against its total."""

    day: str
    #: The total when the day began; where the day was first read later, that
    #: total less what the daily register held.
    baseline: float
    last: float
    at: float
    #: Both counters where the stretch they are compared over began.
    from_total: float
    from_daily: float
    #: The daily register as last read.
    daily: float
    #: Whether the day is counted from the total.
    stuck: bool = False
    #: Whether the register was seen to fall behind this day, or to run ahead
    #: while the day is counted from the total.
    behind: bool = False
    proof: int = 0
    doubted: int = 0

    def update(self, at: float, day: str, daily: float, total: float) -> None:
        """Take one reading of the pair."""
        gap = at - self.at
        if total < self.last - _STEP or (gap <= _MAX_GAP and total > self.last + _JUMP):
            self.doubted += 1
            if self.doubted < _READINGS:
                return
            # It stays there: the counter itself moved, and no energy did.
            self.baseline = total
            self._compare_from(total, daily)
        self.doubted = 0
        if day > self.day:
            if not self.behind and self.today >= _RISE:
                self.stuck = False
            self.day, self.behind = day, False
            if gap <= _MAX_GAP:
                self.baseline = self.last
                # Not zeroed yet, it still holds yesterday's.
                self._compare_from(self.last, 0.0 if daily < self.daily else daily)
            else:
                self.baseline = total - daily
                self._compare_from(total, daily)
        self.last, self.at, self.daily = total, at, daily
        self._judge(daily)

    def _compare_from(self, total: float, daily: float) -> None:
        """Begin a new stretch here."""
        self.from_total, self.from_daily, self.proof = total, daily, 0

    def _judge(self, daily: float) -> None:
        """Compare what both rose since the stretch began."""
        if daily < self.from_daily:
            # Zeroed, by its own midnight or a misread: nothing to compare with.
            self._compare_from(self.last, daily)
            return
        rose = self.last - self.from_total
        if daily - self.from_daily - rose >= _LEAD - _STEP:
            self.behind = self.behind or self.stuck
            self._compare_from(self.last, daily)
            return
        if rose < _RISE - _STEP:
            return
        if daily - self.from_daily >= rose / 2:
            self._compare_from(self.last, daily)
            return
        self.proof += 1
        if self.proof >= _READINGS:
            self.stuck = self.behind = True

    @property
    def missed(self) -> float:
        """What the total rose more than its daily register over the stretch."""
        return self.last - self.from_total - (self.daily - self.from_daily)

    @property
    def today(self) -> float:
        """What the total rose since the day began."""
        return round(max(self.last - self.baseline, 0.0), 1)


_KEPT = frozenset(field.name for field in fields(_Counter))


class GridDay:
    """Import and export since the inverter's midnight, from the totals."""

    def __init__(self) -> None:
        """Start with nothing seen: every daily register is taken at its word."""
        self._counters: dict[str, _Counter] = {}
        #: The inverter's clock less UTC, in seconds; None until it was read.
        self._offset: float | None = None

    def note_clock(self, at: float, clock: datetime) -> None:
        """Take a reading of the inverter's clock, made at `at` (UTC, epoch).

        `clock` is its local time labelled UTC: only its distance counts.

        Not in the hour either side of midnight, where the date and the time
        may not have rolled over together.
        """
        if 1 <= clock.hour < 23:
            self._offset = clock.timestamp() - at

    def update(self, at: float, read: Callable[[str], Any]) -> None:
        """Take one poll's counters; `read` returns a field, None if unread.

        Nothing is taken before the inverter's clock is known: without it
        there is no telling which day the counters belong to.
        """
        if self._offset is None:
            return
        day = datetime.fromtimestamp(at + self._offset, UTC).date().isoformat()
        for name, total_name in GRID_COUNTERS.items():
            daily, total = read(name), read(total_name)
            if not isinstance(daily, int | float) or not isinstance(total, int | float):
                continue
            if (counter := self._counters.get(name)) is None:
                self._counters[name] = _Counter(
                    day,
                    baseline=float(total - daily),
                    last=float(total),
                    at=at,
                    from_total=float(total),
                    from_daily=float(daily),
                    daily=float(daily),
                )
            else:
                counter.update(at, day, float(daily), float(total))

    def value(self, name: str) -> float | None:
        """Return the day's energy of a register that fell behind, else None."""
        counter = self._counters.get(name)
        return counter.today if counter is not None and counter.stuck else None

    @property
    def worth_keeping(self) -> bool:
        """Whether a restart would lose something: a total running ahead."""
        return any(
            counter.stuck or counter.missed >= _RISE / 2
            for counter in self._counters.values()
        )

    def as_dict(self) -> dict[str, Any]:
        """Return what `restore` takes, as plain JSON."""
        return {
            "offset": self._offset,
            "counters": {name: asdict(c) for name, c in self._counters.items()},
        }

    def restore(self, stored: Mapping[str, Any]) -> None:
        """Take up what an earlier run kept; anything unreadable is left out."""
        counters: dict[str, _Counter] = {}
        for name, kept in (stored.get("counters") or {}).items():
            if name in GRID_COUNTERS and isinstance(kept, Mapping):
                # A file from before 1.0.11 knows only a register at 0 since the
                # day began, and holds a key that is gone.
                known: dict[str, Any] = {
                    "from_total": kept.get("baseline"),
                    "from_daily": 0.0,
                    "daily": 0.0,
                } | {key: v for key, v in kept.items() if key in _KEPT}
                try:
                    counter = _Counter(**known)
                except TypeError:
                    continue
                # The right keys with a wrong value would fail in `update`,
                # on every poll.
                if isinstance(counter.day, str) and all(
                    isinstance(v, int | float) and not isinstance(v, bool)
                    for v in (
                        counter.baseline,
                        counter.last,
                        counter.at,
                        counter.from_total,
                        counter.from_daily,
                        counter.daily,
                    )
                ):
                    counters[name] = counter
        self._counters = counters
        offset = stored.get("offset")
        self._offset = float(offset) if isinstance(offset, int | float) else None
