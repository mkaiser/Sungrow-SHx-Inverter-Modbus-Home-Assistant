"""The day's grid import and export, where the daily registers stand still.

Some inverters keep 13036 (daily import) and 13045 (daily export) at 0 while
the lifetime totals beside them count (wiki: `entities/device-sh-t.md`, *The
export counters*). Nothing in one reading tells that from a day without grid
energy, so it is watched: a daily register at 0 all day while its total rises
by a kWh does not count, and from then on the day is the total now less the
total when the day began.

The day is the inverter's, not the host's: the other daily counters begin again
by its clock, and a consumption computed from both must not see two midnights.

Plain arithmetic over (time, day, counters), like `daily_cycle` next door: no
Home Assistant and no clock of its own.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from typing import Any

#: Each daily register that can stand still, and the total beside it.
GRID_COUNTERS: dict[str, str] = {
    "daily_imported_energy": "total_imported_energy",
    "daily_exported_energy": "total_exported_energy",
}

#: What a total has to rise, in kWh, with its daily register at 0 throughout:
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


@dataclass
class _Counter:
    """One daily register, watched against its total."""

    day: str
    #: The total when the day began, or when it was first read that day.
    baseline: float
    last: float
    at: float
    #: Whether the daily register was above 0 at any time this day.
    moved: bool = False
    #: Whether it was seen to stand still; kept until it moves.
    stuck: bool = False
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
        self.doubted = 0
        if day > self.day:
            self.day = day
            self.baseline = self.last if gap <= _MAX_GAP else total
            self.moved, self.proof = False, 0
        self.last, self.at = total, at
        if daily > 0:
            self.moved, self.stuck, self.proof = True, False, 0
        elif not self.moved and total - self.baseline >= _RISE - _STEP:
            self.proof += 1
            self.stuck = self.stuck or self.proof >= _READINGS

    @property
    def today(self) -> float:
        """What the total rose since the day began."""
        return round(max(self.last - self.baseline, 0.0), 1)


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
                    day, float(total), float(total), at, moved=daily > 0
                )
            else:
                counter.update(at, day, float(daily), float(total))

    def value(self, name: str) -> float | None:
        """Return the day's energy of a register that stands still, else None."""
        counter = self._counters.get(name)
        return counter.today if counter is not None and counter.stuck else None

    @property
    def worth_keeping(self) -> bool:
        """Whether a restart would lose something: a register at 0 beside a rise."""
        return any(
            counter.stuck or (not counter.moved and counter.today > 0)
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
            if name in GRID_COUNTERS:
                try:
                    counter = _Counter(**kept)
                except TypeError:
                    continue
                # The right keys with a wrong value would fail in `update`,
                # on every poll.
                if isinstance(counter.day, str) and all(
                    isinstance(v, int | float) and not isinstance(v, bool)
                    for v in (counter.baseline, counter.last, counter.at)
                ):
                    counters[name] = counter
        self._counters = counters
        offset = stored.get("offset")
        self._offset = float(offset) if isinstance(offset, int | float) else None
