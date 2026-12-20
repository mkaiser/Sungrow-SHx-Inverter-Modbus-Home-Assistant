"""Asking for units that may not be there, without losing the ones that are.

A unit nobody answers on costs its own timeout, and behind some endpoints more:
the Modbus proxy in front of gerd's WiNet-S held the link for about 20 s after
one, and every question in that time was lost, of units that do answer too
(`.wiki/wiki/concepts/contention.md`). So a probe that got no answer waits for
the inverter to answer again before the next one is sent. The integration's
setup and the diagnosis scripts probe through it.
"""

from __future__ import annotations

from collections.abc import Callable
import logging
from typing import Any

from modbus_connection import (
    ModbusError,
    ModbusExceptionError,
    ModbusTimeoutError,
    ModbusUnit,
)

from .battery import INVERTER_TYPE

_LOGGER = logging.getLogger(__name__)

#: How often the inverter is asked whether the link is back. Each ask that gets
#: nothing waits out the link's own timeout (10 s), so this outlasts the 20 s
#: measured.
LINK_BACK_ASKS = 3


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
        self._dead = False

    @property
    def silent(self) -> frozenset[int]:
        """The units that never answered while the inverter did, skipped ones too."""
        return frozenset(self._skip | self._lost) - self._answered

    def __call__(self, unit_id: int) -> Any:
        """Return a unit that can be read as the library's probes read one."""
        if unit_id in self._skip:
            return _SkippedUnit()
        return _ProbedUnit(self._unit_for(unit_id), unit_id, self)

    def answered(self, unit_id: int) -> None:
        """Note that this unit is there: it gave words, or a refusal."""
        self._answered.add(unit_id)

    async def async_lost(self, unit_id: int) -> None:
        """Wait for the link; the unit was silent only if the inverter is not."""
        if await self.async_link_back():
            self._lost.add(unit_id)

    async def async_link_back(self) -> bool:
        """Wait until the inverter answers, or give up for good after a few asks.

        For good, so an endpoint that went away costs this once and not after
        every unit.
        """
        if self._dead:
            return False
        unit = self._unit_for(self._inverter_unit)
        for _ask in range(LINK_BACK_ASKS):
            try:
                await unit.read_input_registers(INVERTER_TYPE.address, 1)
            except ModbusExceptionError:
                return True  # A refusal is an answer.
            except (ModbusError, TimeoutError, OSError) as err:
                _LOGGER.debug("The link is not back after a silent unit: %s", err)
                continue
            return True
        self._dead = True
        return False


class _ProbedUnit:
    """One unit whose lost reads wait for the link before they are reported."""

    def __init__(self, unit: ModbusUnit, unit_id: int, prober: Prober) -> None:
        self._unit = unit
        self._unit_id = unit_id
        self._prober = prober

    async def read_input_registers(self, address: int, count: int) -> list[int]:
        """Read, as the unit does; raise what it raises."""
        try:
            words = list(await self._unit.read_input_registers(address, count))
        except ModbusExceptionError:
            self._prober.answered(self._unit_id)
            raise
        except (ModbusError, TimeoutError, OSError):
            await self._prober.async_lost(self._unit_id)
            raise
        self._prober.answered(self._unit_id)
        return words


class _SkippedUnit:
    """A unit that stayed silent before, and is taken to be silent still."""

    async def read_input_registers(self, _address: int, _count: int) -> list[int]:
        """Raise what a silent unit ends in, without asking it."""
        raise ModbusTimeoutError("silent before, so not asked")
