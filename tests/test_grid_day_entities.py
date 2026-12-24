"""The export sensor of an inverter whose 13045 stands still, over a restart (#786)."""

from __future__ import annotations

from typing import Any
from unittest.mock import patch

from modbus_connection.mock import MockModbusUnit
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus.const import CONF_UNIT_ID, DOMAIN
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant

from .conftest import SERIAL

EXPORT = "sensor.sh10rt_daily_exported_energy"


async def _reload(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()


async def test_the_day_comes_from_the_total_and_outlives_a_restart(
    hass: HomeAssistant,
    hass_storage: dict[str, Any],
    sungrow_unit: MockModbusUnit,
) -> None:
    unit = sungrow_unit
    for offset, part in enumerate((2026, 12, 1, 12, 0, 0)):
        unit.holding[4999 + offset] = part
    unit.input |= {13044: 0, 13045: 18901, 13046: 0}
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={CONF_HOST: "192.168.178.35", CONF_PORT: 502, CONF_UNIT_ID: 1},
        unique_id=SERIAL,
        title="SH10RT",
    )
    entry.add_to_hass(hass)
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit",
        return_value=unit,
    ):
        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        assert float(hass.states.get(EXPORT).state) == 0

        async def poll() -> None:
            runtime = entry.runtime_data
            await runtime.coordinator_for("energy_input").async_refresh()
            await hass.async_block_till_done()

        await poll()
        assert not [key for key in hass_storage if "grid_day" in key]
        unit.input[13045] += 20
        for _ in range(3):
            await poll()
        assert float(hass.states.get(EXPORT).state) == 2.0

        await _reload(hass, entry)
        assert float(hass.states.get(EXPORT).state) == 2.0
        assert f"{DOMAIN}.grid_day.{entry.entry_id}" in hass_storage

        await hass.config_entries.async_remove(entry.entry_id)
        await hass.async_block_till_done()
    assert f"{DOMAIN}.grid_day.{entry.entry_id}" not in hass_storage
