"""Register 13074, the export limit, is read-only on a cluster member.

At two cluster masters on P023 the limit did not hold an export made by a
forced discharge, and no cluster there has been watched exporting from PV
(wiki: register-13074). So a member gets the sensor in place of the number,
and the capability test goes on measuring it.
"""

from __future__ import annotations

from unittest.mock import patch

from modbus_connection.mock import MockModbusUnit
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus.const import CONF_UNIT_ID, DOMAIN
from custom_components.sungrow_modbus.diagnostics import (
    async_get_config_entry_diagnostics,
)
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from sungrow_modbus.capability_test import probes

from .conftest import SERIAL

ENTRY_DATA = {CONF_HOST: "127.0.0.1", CONF_PORT: 5020, CONF_UNIT_ID: 1}

#: Protocol addresses, one below the register numbers 13074 and 33500.
EXPORT_LIMIT_ADDRESS = 13073
CLUSTER_MODE_ADDRESS = 33499
KEY = "export_power_limit"


async def _setup(hass: HomeAssistant, unit: MockModbusUnit) -> MockConfigEntry:
    unit.holding[EXPORT_LIMIT_ADDRESS] = 4200
    entry = MockConfigEntry(
        domain=DOMAIN, data=ENTRY_DATA, unique_id=SERIAL, title="SH10RT"
    )
    entry.add_to_hass(hass)
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit", return_value=unit
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    return entry


def _entity_id(hass: HomeAssistant, domain: str, key: str = KEY) -> str | None:
    return er.async_get(hass).async_get_entity_id(domain, DOMAIN, f"{SERIAL}_{key}")


async def test_a_cluster_member_gets_the_sensor_and_no_number(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    sungrow_unit.holding[CLUSTER_MODE_ADDRESS] = 0xAA
    await _setup(hass, sungrow_unit)

    assert _entity_id(hass, "number") is None
    sensor_id = _entity_id(hass, "sensor")
    assert sensor_id is not None
    state = hass.states.get(sensor_id)
    assert float(state.state) == 4200
    assert state.attributes["unit_of_measurement"] == "W"
    # Feed-in limitation itself can still be switched.
    assert _entity_id(hass, "switch", "export_power_limit_mode") is not None


@pytest.mark.parametrize("word", [0x55, 0, 0xFFFF, None])
async def test_any_other_answer_at_33500_keeps_the_number(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit, word: int | None
) -> None:
    if word is None:
        sungrow_unit.holding.pop(CLUSTER_MODE_ADDRESS, None)
    else:
        sungrow_unit.holding[CLUSTER_MODE_ADDRESS] = word
    await _setup(hass, sungrow_unit)

    assert _entity_id(hass, "number") is not None
    assert _entity_id(hass, "sensor") is None


async def test_a_late_33500_reloads_so_the_number_goes(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    sungrow_unit.holding[CLUSTER_MODE_ADDRESS] = 0xFFFF
    entry = await _setup(hass, sungrow_unit)
    coordinator = entry.runtime_data.coordinators["cluster_mode"]

    sungrow_unit.holding[CLUSTER_MODE_ADDRESS] = 0xAA
    with patch.object(hass.config_entries, "async_schedule_reload") as reload:
        await coordinator.async_refresh()
        await hass.async_block_till_done()

    reload.assert_called_once_with(entry.entry_id)


@pytest.mark.parametrize("word", [0xAA, 0xFFFF])
async def test_the_number_of_an_earlier_setup_goes_at_a_cluster_only(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit, word: int
) -> None:
    """An update or a new cluster; an unread 33500 takes no control away."""
    sungrow_unit.holding[CLUSTER_MODE_ADDRESS] = 0x55
    entry = await _setup(hass, sungrow_unit)
    number_id = _entity_id(hass, "number")
    assert number_id is not None

    sungrow_unit.holding[CLUSTER_MODE_ADDRESS] = word
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit",
        return_value=sungrow_unit,
    ):
        assert await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()

    assert _entity_id(hass, "number") == (None if word == 0xAA else number_id)


async def test_the_diagnostics_say_why_the_number_is_missing(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    sungrow_unit.holding[CLUSTER_MODE_ADDRESS] = 0xAA
    entry = await _setup(hass, sungrow_unit)

    document = await async_get_config_entry_diagnostics(hass, entry)
    assert "withheld by cluster_member" in str(document)


def test_the_capability_test_still_measures_it() -> None:
    assert KEY in probes.UNBOUNDED
