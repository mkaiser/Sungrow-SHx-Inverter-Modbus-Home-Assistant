"""Under an external energy manager the grid and the load are no reading.

An inverter driven by an iHomeManager (13050 = 3) has its meter on the
manager's side: its own load (13008), meter (5601) and export (13010) read 0
throughout, and so do the meter phases and the daily import and export
(`.wiki/wiki/sources/anon-sh10rt-20-2026-12-12-summary.md`). Shown as 0 W,
that is a house with no load and no grid; shown as unavailable, it is a
house this inverter cannot see. A nonzero reading on any of the three means a
meter does answer here, and everything stays.
"""

from __future__ import annotations

from unittest.mock import patch

from modbus_connection.mock import MockModbusConnection, MockModbusUnit
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus.const import CONF_UNIT_ID, DOMAIN
from homeassistant.const import CONF_HOST, CONF_PORT, STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from sungrow_modbus import TIER_COMPONENTS, SungrowInverter
from sungrow_modbus.hybrid_inverter.derived import EXTERNAL_EMS

from .conftest import SERIAL

ENTRY_DATA = {CONF_HOST: "127.0.0.1", CONF_PORT: 5020, CONF_UNIT_ID: 1}

#: Protocol addresses: 13050 the EMS mode, 13008 the load, 5601 the meter,
#: 13010 the export, each a two-word value low word first.
EMS = 13049
LOAD = 13007
METER = 5600
EXPORT = 13009


def _unmeasured(unit: MockModbusUnit, load: int = 0) -> None:
    unit.holding[EMS] = EXTERNAL_EMS
    for address in (METER, EXPORT):
        unit.input[address] = 0
        unit.input[address + 1] = 0
    unit.input[LOAD] = load
    unit.input[LOAD + 1] = 0


async def _inverter(ems: int, load: int = 0) -> SungrowInverter:
    unit = MockModbusConnection().for_unit(1)
    unit.input = {}
    unit.holding = {}
    _unmeasured(unit, load)
    unit.holding[EMS] = ems
    device = SungrowInverter(unit)
    for tier in TIER_COMPONENTS:
        await device.async_update_tier(tier)
    return device


async def test_external_ems_with_every_reading_zero_is_unmeasured() -> None:
    assert (await _inverter(EXTERNAL_EMS)).derived.grid_unmeasured


async def test_a_load_reading_means_a_meter_answers() -> None:
    assert not (await _inverter(EXTERNAL_EMS, load=1200)).derived.grid_unmeasured


@pytest.mark.parametrize("ems", [0, 2, 4])
async def test_the_inverters_own_ems_modes_are_measured(ems: int) -> None:
    assert not (await _inverter(ems)).derived.grid_unmeasured


@pytest.fixture
async def entry(hass: HomeAssistant, sungrow_unit: MockModbusUnit) -> MockConfigEntry:
    _unmeasured(sungrow_unit)
    entry = MockConfigEntry(
        domain=DOMAIN, data=ENTRY_DATA, unique_id=SERIAL, title="SH10RT"
    )
    entry.add_to_hass(hass)
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit",
        return_value=sungrow_unit,
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    return entry


def _state(hass: HomeAssistant, key: str) -> str:
    entity_id = er.async_get(hass).async_get_entity_id(
        "sensor", DOMAIN, f"{SERIAL}_{key}"
    )
    assert entity_id is not None, key
    state = hass.states.get(entity_id)
    assert state is not None, entity_id
    return state.state


async def _poll(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    for coordinator in set(entry.runtime_data.coordinators.values()):
        await coordinator.async_refresh()
    await hass.async_block_till_done()


async def test_the_load_and_grid_are_unavailable_not_zero(
    hass: HomeAssistant, entry: MockConfigEntry, sungrow_unit: MockModbusUnit
) -> None:
    assert _state(hass, "load_power") == STATE_UNAVAILABLE
    assert _state(hass, "meter_active_power") == STATE_UNAVAILABLE
    assert _state(hass, "import_power") == STATE_UNAVAILABLE
    assert _state(hass, "daily_consumed_energy") == STATE_UNAVAILABLE
    assert _state(hass, "battery_level") != STATE_UNAVAILABLE
    sungrow_unit.input[LOAD] = 1200
    await _poll(hass, entry)
    assert _state(hass, "load_power") == "1200"
    assert _state(hass, "meter_active_power") == "0"
    assert _state(hass, "import_power") == "0"
