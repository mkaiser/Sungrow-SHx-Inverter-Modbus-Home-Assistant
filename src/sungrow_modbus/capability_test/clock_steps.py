"""Reading, moving and putting back the inverter's clock, by its offset.

A clock cannot be restored to the words it held: they are a time that has
passed. What the snapshot keeps is the clock's offset to UTC, under
`CLOCK_OFFSET`, and a restore writes the time that offset gives now.
"""

from __future__ import annotations

import logging

from modbus_connection import ModbusError

from ..clock import CLOCK_ADDRESS, CLOCK_WORDS, decode, offset_to_utc, words_at
from .base import CapabilityTestBase, refused
from .records import RestoreResult, Snapshot
from .thresholds import CLOCK_TOLERANCE_S, RESTORE_ATTEMPTS, RESTORE_PAUSE
from .verdicts import DROPPED, REFUSED

_LOGGER = logging.getLogger(__name__)

#: The snapshot's name for the clock: seconds, the clock less UTC. No register
#: holds it.
CLOCK_OFFSET = "system_clock_offset"


class ClockSteps(CapabilityTestBase):
    """What the clock check and the restore share."""

    async def _clock_offset(self) -> float | None:
        """Read the clock's offset to UTC, or None where it did not read."""
        before = self.wall_time()
        try:
            words = await self.inverter.async_read_words(
                "holding", CLOCK_ADDRESS, CLOCK_WORDS
            )
        except (ModbusError, TimeoutError, OSError) as err:
            _LOGGER.debug("capability test: the inverter's clock did not read: %s", err)
            return None
        clock = decode(words)
        if clock is None:
            return None
        return offset_to_utc(clock, (before + self.wall_time()) / 2)

    async def _write_clock(self, offset: float) -> str | None:
        """Set the clock to this offset. A verdict word on failure, else None."""
        if self.options.dry_run:
            return None
        await self._touch(CLOCK_OFFSET)
        try:
            await self.inverter.async_write_block(
                CLOCK_ADDRESS, words_at(offset, self.wall_time())
            )
        except (ModbusError, TimeoutError, OSError) as err:
            self.refusals[CLOCK_OFFSET] = f"{type(err).__name__}: {err}"
            return REFUSED if refused(err) else DROPPED
        return None

    async def _restore_clock(self, snapshot: Snapshot) -> RestoreResult | None:
        """Give the clock its offset back, or None where it was never written.

        Over a cable a clock already there is left alone. Through a dongle it
        is always written, as every register is; its reading counts only when
        it agrees, and a write the dongle took counts too.
        """
        original = float(snapshot.values[CLOCK_OFFSET])
        if snapshot.touched is not None and CLOCK_OFFSET not in snapshot.touched:
            return None
        now = await self._clock_offset()
        row = RestoreResult(
            field=CLOCK_OFFSET,
            original=round(original, 1),
            readback=None if now is None else round(now, 1),
            restored=True,
            attempts=0,
            detail="already at its original offset",
        )
        if self.direct is True and _same(now, original):
            return row
        detail: str | None = None
        for attempt in range(1, RESTORE_ATTEMPTS + 1):
            failure = await self._write_clock(original)
            await self.clock.sleep(self.WRITE_SETTLE)
            now = await self._clock_offset()
            row = row._replace(
                readback=None if now is None else round(now, 1), attempts=attempt
            )
            if _same(now, original):
                return row._replace(detail=None)
            if failure is None and self.direct is False:
                return row._replace(
                    detail=(
                        "written back through a WiNet-S, which took the write; "
                        "its readback may be a stale cache"
                    )
                )
            detail = (
                f"the write {failure}"
                if failure is not None
                else "wrote it back but did not read it there"
            )
            if attempt < RESTORE_ATTEMPTS:
                await self.clock.sleep(RESTORE_PAUSE)
        _LOGGER.warning("capability test could not restore the clock: %s", detail)
        return row._replace(restored=False, detail=detail)


def _same(offset: float | None, wanted: float) -> bool:
    return offset is not None and abs(offset - wanted) <= CLOCK_TOLERANCE_S
