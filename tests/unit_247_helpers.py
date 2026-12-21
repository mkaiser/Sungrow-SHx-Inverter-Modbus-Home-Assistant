"""An iHomeManager or a Logger entry, built from Sungrow's documents."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from unittest.mock import patch

from modbus_connection.mock import MockModbusConnection, MockModbusUnit
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus.const import (
    CONF_KIND,
    CONF_TLS,
    CONF_UNIT_ID,
    DOMAIN,
    KIND_IHOMEMANAGER,
)
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from sungrow_modbus.dump import IHOMEMANAGER_BANDS, LOGGER_BANDS

HOST = "192.168.1.70"


#: Text where a serial could be, planted in a gap no field reads.
GAP_TEXT = [0x4131, 0x3233, 0x3435, 0x3637, 0x3839]


def filled(inputs: dict[int, int], bands) -> dict[int, int]:
    for space, start, count, _why in bands:
        if space == "input":
            for address in range(start, start + count):
                inputs.setdefault(address, 0)
    return inputs


def unit_247(kind: str) -> MockModbusUnit:
    unit = MockModbusConnection().for_unit(247)
    if kind == KIND_IHOMEMANAGER:
        # 8001-8002 low word first, as the unit measured on 2026-11-10 sends "AW0".
        inputs = {7999: 0x072A, 8000: 0x3000, 8001: 0x4157, 8002: 0x0200, 8003: 0x0100}
        inputs.update({8400 + i: w for i, w in enumerate(GAP_TEXT)})
        unit.input = filled(inputs, IHOMEMANAGER_BANDS)
        unit.holding = {
            a: 0
            for space, start, count, _ in IHOMEMANAGER_BANDS
            if space == "holding"
            for a in range(start, start + count)
        }
    else:
        inputs = {7999: 0x0710, 8000: 0x4157, 8001: 0x3000, 8002: 0x0200, 8003: 0x0100}
        inputs.update({8039 + i: w for i, w in enumerate(GAP_TEXT)})
        unit.input = filled(inputs, LOGGER_BANDS)
        unit.holding = dict.fromkeys(range(7999, 8199), 0)
    return unit


@asynccontextmanager
async def temporary_unit(unit: MockModbusUnit) -> AsyncIterator[MockModbusUnit]:
    """Stand in for `async_get_temporary_unit`, around one unit."""
    yield unit


async def setup_unit_247(
    hass: HomeAssistant,
    kind: str,
    port: int = 502,
    unit: MockModbusUnit | None = None,
) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            CONF_HOST: HOST,
            CONF_PORT: port,
            CONF_UNIT_ID: 247,
            CONF_KIND: kind,
            CONF_TLS: False,
        },
        unique_id=f"{kind}-{HOST}-{port}",
        title=kind,
    )
    entry.add_to_hass(hass)
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit",
        return_value=unit or unit_247(kind),
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    return entry
