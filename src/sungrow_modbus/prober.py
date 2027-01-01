"""Asking for units that may not be there, without losing the ones that are.

A unit nobody answers on costs its own timeout, and behind some endpoints more:
the Modbus proxy in front of gerd's WiNet-S held the link for about 20 s after
one, and every question in that time was lost, of units that do answer too
(`.wiki/wiki/concepts/contention.md`). So a probe that got no answer waits for
the inverter to answer again before the next one is sent. The integration's
setup and the diagnosis scripts probe through it.

One lost read is not a unit that is not there: a busy dongle loses one, and
the integration keeps a silent unit and does not ask it again
(`silent_units.py`). So a unit is asked once more, after the link is back and
a pause, before it counts as silent.

Nor is a busy answer, 0x04 or 0x06 (`model.SETTLES_NOTHING`): it says "ask me
later", and a WiNet-S shared with other clients sends it to reads it answers a
moment later. So it is asked once more the same way, and where it is busy
still, the unit is neither there nor silent but `busy`: the sweep does not walk
on past it, nothing keeps it silent, and the entry asks it again later
(`subdevice_retry.py`).
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from typing import Any

from modbus_connection import (
    ModbusError,
    ModbusExceptionError,
    ModbusTimeoutError,
    ModbusUnit,
)

from .battery import INVERTER_TYPE
from .device import async_link_back
from .dump import CONTENTION_BACKOFF
from .model import SETTLES_NOTHING

#: How long a unit that did not answer, or answered busy, is left alone before
#: its one more ask, once the inverter answers again: the first step of the
#: contention backoff, because a short retry is not a retry. Each unit that is
#: not there costs this and a second timeout, once: the integration keeps the
#: answer. A busy unit costs it once too; a unit that answered costs nothing.
RETRY_PAUSE = CONTENTION_BACKOFF[0]


class Prober:
    """Hand out an endpoint's units for probing; a lost read awaits the link."""

    def __init__(
        self,
        unit_for: Callable[[int], ModbusUnit],
        inverter_unit: int,
        skip: frozenset[int] = frozenset(),
    ) -> None:
        """Hold the endpoint and the unit that is known to answer.

        A unit in `skip` is not asked: it reads as silent at once.
        """
        self._unit_for = unit_for
        self._inverter_unit = inverter_unit
        self._skip = skip
        self._answered: set[int] = set()
        self._lost: set[int] = set()
        self._busy: set[int] = set()
        self._asked_again: set[int] = set()
        self._dead = False

    @property
    def silent(self) -> frozenset[int]:
        """The units that never answered while the inverter did, skipped ones too.

        Not a busy one: it answered, if only to say "later".
        """
        return frozenset(self._skip | self._lost) - self._answered - self._busy

    @property
    def busy(self) -> frozenset[int]:
        """The units a read of which ended busy, after its one more ask.

        What that read asked is open, whatever else the unit answered.
        """
        return frozenset(self._busy)

    def __call__(self, unit_id: int) -> Any:
        """Return a unit that can be read as the library's probes read one."""
        if unit_id in self._skip:
            return _SkippedUnit()
        return _ProbedUnit(self._unit_for(unit_id), unit_id, self)

    def ask_skipped(self, units: frozenset[int]) -> bool:
        """Ask these from now on, skipped or not; whether any of them was."""
        asked = self._skip & units
        self._skip -= units
        return bool(asked)

    def has_answered(self, unit_id: int) -> bool:
        """Whether this unit gave words or a refusal, to any probe so far.

        A busy answer is neither: it settles nothing.
        """
        return unit_id in self._answered

    def answered(self, unit_id: int) -> None:
        """Note that this unit is there: it gave words, or a refusal."""
        self._answered.add(unit_id)

    def answered_busy(self, unit_id: int) -> None:
        """Note that a read of this unit ended busy: asked again later."""
        self._busy.add(unit_id)

    async def async_lost(self, unit_id: int, busy: bool = False) -> None:
        """Wait for the link; the unit was silent only if the inverter is not.

        `busy`: the read was answered busy before it got no answer, so the
        unit is busy rather than silent.
        """
        if await self.async_link_back():
            (self._busy if busy else self._lost).add(unit_id)

    async def async_ask_again(self, unit_id: int, busy: bool = False) -> bool:
        """Whether a unit that did not answer, or answered busy, gets its one more ask.

        Once per unit, and only where the inverter answers again: then after
        `RETRY_PAUSE`. A unit that answered before is not asked twice after a
        lost read, which is the link's; after a busy answer it is, because
        that settled nothing about the register asked.
        """
        if unit_id in self._asked_again or (unit_id in self._answered and not busy):
            return False
        self._asked_again.add(unit_id)
        if not await self.async_link_back():
            return False
        await asyncio.sleep(RETRY_PAUSE)
        return True

    async def async_link_back(self) -> bool:
        """Wait until the inverter answers, or give up for good after a few asks.

        For good, so an endpoint that went away costs this once and not after
        every unit.
        """
        if self._dead:
            return False
        unit = self._unit_for(self._inverter_unit)
        if await async_link_back(unit, INVERTER_TYPE.address):
            return True
        self._dead = True
        return False


class _ProbedUnit:
    """One unit whose lost reads and busy answers are asked once more."""

    def __init__(self, unit: ModbusUnit, unit_id: int, prober: Prober) -> None:
        self._unit = unit
        self._unit_id = unit_id
        self._prober = prober

    async def read_input_registers(self, address: int, count: int) -> list[int]:
        """Read, as the unit does; raise what it raises."""
        busy = False
        for last in (False, True):
            try:
                return await self._read(address, count)
            except SETTLES_NOTHING:
                busy = True
                if last or not await self._prober.async_ask_again(
                    self._unit_id, busy=True
                ):
                    self._prober.answered_busy(self._unit_id)
                    raise
            except ModbusExceptionError:
                raise
            except (ModbusError, TimeoutError, OSError):
                if last or not await self._prober.async_ask_again(self._unit_id):
                    await self._prober.async_lost(self._unit_id, busy)
                    raise
        raise AssertionError("unreachable")

    async def _read(self, address: int, count: int) -> list[int]:
        """Read once; words and a refusal both say the unit is there, busy not."""
        try:
            words = list(await self._unit.read_input_registers(address, count))
        except SETTLES_NOTHING:
            raise
        except ModbusExceptionError:
            self._prober.answered(self._unit_id)
            raise
        self._prober.answered(self._unit_id)
        return words


class _SkippedUnit:
    """A unit that stayed silent before, and is taken to be silent still."""

    async def read_input_registers(self, _address: int, _count: int) -> list[int]:
        """Raise what a silent unit ends in, without asking it."""
        raise ModbusTimeoutError("silent before, so not asked")
