"""The inverter's self consumption through an idle night (#843).

In Standby the balance sees nothing, so the sensor says unknown instead of
holding the evening's average, and the energy counter stands still. The
balance itself is `tests/test_derived.py`'s.
"""

from __future__ import annotations

from typing import Any
from unittest.mock import patch

from modbus_connection.mock import MockModbusUnit
import pytest

from custom_components.sungrow_modbus.const import DOMAIN
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from .conftest import SERIAL
from .flow_helpers import setup_inverter_entry

#: Far enough past the real clock that every patched poll comes after it.
_START = 10_000_000.0


def _set(unit: MockModbusUnit, address: int, value: int) -> None:
    """Write a signed 32-bit value over its word pair, low word first."""
    unit.input[address] = value & 0xFFFF
    unit.input[address + 1] = (value >> 16) & 0xFFFF


async def test_an_idle_night_is_unknown_and_adds_no_energy(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    for current in (5011, 5013):
        sungrow_unit.input[current] = 0
    _set(sungrow_unit, 5213, 0)  # battery idle
    _set(sungrow_unit, 5016, 2000)
    _set(sungrow_unit, 13033, 1850)
    entry = await setup_inverter_entry(hass, sungrow_unit)
    registry = er.async_get(hass)
    power, energy = (
        registry.async_get_entity_id("sensor", DOMAIN, f"{SERIAL}_{key}")
        for key in ("inverter_self_consumption", "inverter_self_consumption_energy")
    )
    assert power is not None
    assert energy is not None
    # The balance's registers, last the group whose poll the sensor follows.
    coordinators: list[Any] = [
        entry.runtime_data.coordinator_for(component)
        for component in ("fast_input", "realtime_input")
    ]

    async def poll(now: float) -> tuple[str, str]:
        with patch.object(hass.loop, "time", return_value=_START + now):
            for coordinator in coordinators:
                await coordinator.async_refresh()
            await hass.async_block_till_done()
            return hass.states.get(power).state, hass.states.get(energy).state

    for now in range(0, 1200, 10):
        shown, counted = await poll(now)
    assert float(shown) == pytest.approx(150)
    assert float(counted) > 0

    _set(sungrow_unit, 5016, 0)
    _set(sungrow_unit, 13033, 0)
    shown, _ = await poll(1200)
    assert float(shown) == pytest.approx(150)
    shown, at_night = await poll(1200 + 900)
    assert shown == "unknown"
    assert at_night == counted

    _set(sungrow_unit, 13033, -40)  # woken, with nothing to convert yet
    shown, in_the_morning = await poll(30_000)
    assert float(shown) == pytest.approx(40)
    assert in_the_morning == counted
