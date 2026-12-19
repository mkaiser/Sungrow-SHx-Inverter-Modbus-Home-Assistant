"""A wallbox entry set up for its capability test, with a car on it or without."""

from __future__ import annotations

from typing import Any
from unittest.mock import patch

from modbus_connection.mock import MockModbusConnection, MockModbusUnit
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus.const import DOMAIN, WALLBOX_TLS_UNIT
from homeassistant.core import HomeAssistant
from sungrow_modbus.wallbox import capability_test as wct

from .wallbox_helpers import DATA, WALLBOX_SERIAL, WORDS, wallbox_serial_words


def charging_wallbox(*, charging: bool, setting: int = 160) -> MockModbusUnit:
    """Return a mock wallbox, with a car on it or without."""
    unit = MockModbusConnection().for_unit(WALLBOX_TLS_UNIT)
    unit.input = {**WORDS["input"], **wallbox_serial_words(WALLBOX_SERIAL)}
    unit.holding = dict(WORDS["holding"])
    unit.input[wct.RATED_CURRENT] = 320
    unit.input[wct.CHARGING_STATUS_ADDRESS] = 3 if charging else 1
    for address in (wct.PHASE_A_CURRENT, wct.PHASE_B_CURRENT, wct.PHASE_C_CURRENT):
        unit.input[address] = 100 if charging else 0
    unit.input[wct.AVAILABLE_CURRENT] = setting
    unit.holding[wct.OUTPUT_CURRENT] = setting if charging else 0
    unit.holding[wct.START_STOP] = 0
    unit.holding[wct.ENABLED] = 1
    unit.holding[wct.PHASE_SETPOINT] = 0
    return unit


async def setup_wallbox_capability_entry(
    hass: HomeAssistant, wallbox: MockModbusUnit, **options: Any
) -> MockConfigEntry:
    """Set up a wallbox entry of its own, at its own address."""
    entry = MockConfigEntry(
        domain=DOMAIN, data=DATA, options=options, unique_id=WALLBOX_SERIAL
    )
    entry.add_to_hass(hass)
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit",
        return_value=wallbox,
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    return entry
