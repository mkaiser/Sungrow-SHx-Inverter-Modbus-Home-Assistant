"""An inverter's own clock, holding 5000-5005, which an SH and an SG share.

Year, month, day, hour, minute and second, local time with no zone. Sungrow's
documents list the six as readable and writable ("Receive time synchronization
setting of the monitoring system"); none of them names an NTP setting, so
whoever wants the clock right over Modbus writes it.

From github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant (MIT),
where `doc/architecture.md` records which document or measurement each
register comes from. Keep this line with any copy -- `doc/attribution.md`.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime
import time

from modbus_connection.model import Component, integer

from .addresses import reg

#: Protocol address of the year, the first of the six words.
CLOCK_ADDRESS = reg(5000)
CLOCK_WORDS = 6


def decode(words: Sequence[object]) -> datetime | None:
    """Return the six values as a time without a zone, or None.

    None for a word that did not read, and for six that make no date.
    """
    if len(words) < CLOCK_WORDS:
        return None
    try:
        year, month, day, hour, minute, second = (
            int(word)  # type: ignore[call-overload]
            for word in words[:CLOCK_WORDS]
        )
        return datetime(year, month, day, hour, minute, second)  # noqa: DTZ001
    except (TypeError, ValueError):
        return None


def encode(when: datetime) -> list[int]:
    """Return the six words that set the clock to `when`, as it reads."""
    return [when.year, when.month, when.day, when.hour, when.minute, when.second]


def offset_to_utc(clock: datetime, at: float) -> float:
    """Return the clock less UTC in seconds, read at `at` (epoch).

    The clock is read as if it were UTC, so its time zone is part of the
    offset: only a difference of two offsets says how far a clock moved. It
    shows whole seconds, so on average it is half a second past its reading.
    """
    return clock.replace(tzinfo=UTC).timestamp() + 0.5 - at


def words_at(offset: float, at: float) -> list[int]:
    """Return the words that give the clock this offset to UTC, written at `at`."""
    return encode(datetime.fromtimestamp(at + offset, UTC))


class _TimedBlock(Component):
    """A block that remembers when it was read, apart from its registers.

    A base of its own, because a device lists every public name of a
    component's class as a field.
    """

    read_at: float | None = None
    """When the block last answered (epoch), or None."""

    async def async_update(self, *, notify: bool = True) -> None:
        """Read the block and note the time."""
        await super().async_update(notify=notify)
        self.read_at = time.time()

    @property
    def reading(self) -> tuple[datetime, float] | None:
        """Return the clock as last read and when that was, or None."""
        clock = decode(
            [
                getattr(self, f"system_clock_{part}")
                for part in ("year", "month", "day", "hour", "minute", "second")
            ]
        )
        if clock is None or self.read_at is None:
            return None
        return clock, self.read_at


class SystemClock(_TimedBlock):
    """The inverter's own clock, 6 holding fields, polled in the slowest tier.

    On an SH also read for the day the grid counters belong to
    (`hybrid_inverter.grid_day`) and for the energy history: which of its
    twelve monthly registers is "this month" is the inverter's calendar, not
    Home Assistant's, and the two can disagree for a few minutes either side
    of midnight on the first.
    """

    register_space = "holding"

    system_clock_year = integer(reg(5000), signed=False, nan=65535)
    """System clock: year, 2000-2099."""
    system_clock_month = integer(reg(5001), signed=False, nan=65535)
    """System clock: month, 1-12."""
    system_clock_day = integer(reg(5002), signed=False, nan=65535)
    """System clock: day, 1-31."""
    system_clock_hour = integer(reg(5003), signed=False, nan=65535)
    """System clock: hour, 0-23."""
    system_clock_minute = integer(reg(5004), signed=False, nan=65535)
    """System clock: minute, 0-59."""
    system_clock_second = integer(reg(5005), signed=False, nan=65535)
    """System clock: second, 0-59."""
