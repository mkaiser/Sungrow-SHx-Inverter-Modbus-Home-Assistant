"""An inverter entry and a wallbox entry sharing one wallbox, and their units."""

from __future__ import annotations

from typing import Any
from unittest.mock import patch

from modbus_connection.mock import MockModbusConnection, MockModbusUnit
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus.const import (
    CONF_UNIT_ID,
    DOMAIN,
    WALLBOX_TLS_UNIT,
)
from custom_components.sungrow_modbus.entry_migration import MINOR_VERSION
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant

from .conftest import SERIAL
from .wallbox_helpers import (
    DATA,
    WALLBOX_SERIAL,
    WORDS,
    wallbox_serial_words,
    wallbox_unit,
)

ENTRY_DATA = {CONF_HOST: "127.0.0.1", CONF_PORT: 5020, CONF_UNIT_ID: 1}


def unit_3_words() -> dict[str, dict[int, int]]:
    return {
        **WORDS,
        "input": {**WORDS["input"], **wallbox_serial_words(WALLBOX_SERIAL)},
    }


class Units:
    """Stand in for `async_get_unit`: the inverter, and the wallbox two ways."""

    def __init__(self, inverter: MockModbusUnit) -> None:
        """Answer as `inverter`, and as the wallbox at unit 3 and over TLS."""
        self.inverter = inverter
        self.dongle = wallbox_unit(3, unit_3_words())
        self.direct = wallbox_unit(WALLBOX_TLS_UNIT, unit_3_words())
        self.empty = MockModbusConnection().for_unit(9)
        self.empty.input = {}
        self.empty.holding = {}

    def __call__(self, _hass: Any, _entry: Any, params: Any, unit_id: int) -> Any:
        """Return the unit `async_get_unit` would for these parameters."""
        if type(params).__name__ == "ModbusTlsParams":
            return self.direct if unit_id == WALLBOX_TLS_UNIT else self.empty
        if unit_id == 1:
            return self.inverter
        return self.dongle if unit_id == 3 else self.empty


def inverter_entry(hass: HomeAssistant, **options: Any) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        data=ENTRY_DATA,
        options=options,
        unique_id=SERIAL,
        title="SH10RT",
        minor_version=MINOR_VERSION,
    )
    entry.add_to_hass(hass)
    return entry


def wallbox_entry(hass: HomeAssistant) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        data=DATA,
        unique_id=WALLBOX_SERIAL,
        title="AC22E-01",
        minor_version=MINOR_VERSION,
    )
    entry.add_to_hass(hass)
    return entry


async def set_up_entries(hass: HomeAssistant, units: Units, *entries: MockConfigEntry):
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit", side_effect=units
    ):
        for entry in entries:
            # The first setup loads the integration, which sets up every
            # entry already added; only the ones still waiting are asked.
            if entry.state is ConfigEntryState.NOT_LOADED:
                assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
