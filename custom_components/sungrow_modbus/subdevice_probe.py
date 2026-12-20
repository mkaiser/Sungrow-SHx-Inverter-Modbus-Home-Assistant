"""Asking for units that may not be there, without losing the ones that are.

A unit nobody answers on costs its own timeout, and behind some endpoints more:
the Modbus proxy in front of gerd's WiNet-S held the link for about 20 s after
one, and every question in that time was lost, of units that do answer too
(`.wiki/wiki/concepts/contention.md`). So a probe that got no answer waits for
the inverter to answer again before the next one is sent.
"""

from __future__ import annotations

from collections.abc import Callable
import logging
from typing import Any

from modbus_connection import ModbusError, ModbusExceptionError, ModbusUnit

from sungrow_modbus.battery import INVERTER_TYPE, PACK_UNITS

from .route import ROUTE_MODULE, ROUTE_WINET

_LOGGER = logging.getLogger(__name__)

#: How often the inverter is asked whether the link is back. Each ask that gets
#: nothing waits out the link's own timeout (10 s), so this outlasts the 20 s
#: measured.
LINK_BACK_ASKS = 3


def pack_units(route: str | None) -> tuple[int, ...]:
    """Return the units to look for a battery pack on, the likely one first.

    Through a module the pack is at unit 2 and 200 stays silent, at every house
    read; anywhere else 200 first, because only a pack answers there.
    """
    if route in (ROUTE_WINET, ROUTE_MODULE):
        return tuple(sorted(PACK_UNITS))
    return PACK_UNITS


class Prober:
    """Hand out an endpoint's units for probing; a lost read awaits the link."""

    def __init__(
        self, unit_for: Callable[[int], ModbusUnit], inverter_unit: int
    ) -> None:
        """Hold the endpoint and the unit that is known to answer."""
        self._unit_for = unit_for
        self._inverter_unit = inverter_unit
        self._dead = False

    def __call__(self, unit_id: int) -> Any:
        """Return a unit that can be read as the library's probes read one."""
        return _ProbedUnit(self._unit_for(unit_id), self)

    async def async_link_back(self) -> None:
        """Wait until the inverter answers; give up for good after a few asks.

        For good, so an endpoint that went away costs this once and not after
        every unit.
        """
        if self._dead:
            return
        unit = self._unit_for(self._inverter_unit)
        for _ask in range(LINK_BACK_ASKS):
            try:
                await unit.read_input_registers(INVERTER_TYPE.address, 1)
            except ModbusExceptionError:
                return  # A refusal is an answer.
            except (ModbusError, TimeoutError, OSError) as err:
                _LOGGER.debug("The link is not back after a silent unit: %s", err)
                continue
            return
        self._dead = True


class _ProbedUnit:
    """One unit whose lost reads wait for the link before they are reported."""

    def __init__(self, unit: ModbusUnit, prober: Prober) -> None:
        self._unit = unit
        self._prober = prober

    async def read_input_registers(self, address: int, count: int) -> list[int]:
        """Read, as the unit does; raise what it raises."""
        try:
            return list(await self._unit.read_input_registers(address, count))
        except ModbusExceptionError:
            raise
        except (ModbusError, TimeoutError, OSError):
            await self._prober.async_link_back()
            raise
