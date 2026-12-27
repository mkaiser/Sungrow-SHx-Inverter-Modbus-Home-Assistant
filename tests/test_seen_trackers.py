"""A tracker the entry has seen carry a string survives a setup after dark (T-271).

#831: an update after dark reloaded an SH15T's entry while MPPT3 read 0 V and
0 A, and the probe read that as no third tracker until sunrise.
"""

from __future__ import annotations

from unittest.mock import patch

from modbus_connection.mock import MockModbusUnit
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus.const import (
    CONF_SEEN_TRACKERS,
    CONF_UNIT_ID,
    DOMAIN,
)
from custom_components.sungrow_modbus.entry_setup import build_inputs
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from sungrow_modbus.hybrid_inverter.registers import InverterFastInput

from .conftest import SERIAL

ENTRY_DATA = {CONF_HOST: "127.0.0.1", CONF_PORT: 5020, CONF_UNIT_ID: 1}
VOLTAGE = InverterFastInput.__dict__["mppt3_voltage"].address
CURRENT = InverterFastInput.__dict__["mppt3_current"].address


def _mppt3(unit: MockModbusUnit, volts_tenths: int, amps_tenths: int) -> None:
    unit.input[VOLTAGE] = volts_tenths
    unit.input[CURRENT] = amps_tenths


async def _set_up(
    hass: HomeAssistant, unit: MockModbusUnit, **data: object
) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN, data={**ENTRY_DATA, **data}, unique_id=SERIAL, title="SH10RT"
    )
    entry.add_to_hass(hass)
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit",
        return_value=unit,
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    return entry


async def _reload(
    hass: HomeAssistant, entry: MockConfigEntry, unit: MockModbusUnit
) -> None:
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit",
        return_value=unit,
    ):
        assert await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()


def _entity_id(hass: HomeAssistant) -> str:
    registry = er.async_get(hass)
    return next(
        e.entity_id
        for e in registry.entities.values()
        if e.platform == DOMAIN and e.unique_id.endswith("mppt3_voltage")
    )


async def test_a_tracker_seen_by_day_is_made_again_at_night(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    _mppt3(sungrow_unit, 4125, 31)
    entry = await _set_up(hass, sungrow_unit)
    assert entry.data[CONF_SEEN_TRACKERS] == ["mppt3"]

    _mppt3(sungrow_unit, 0, 0)
    await _reload(hass, entry, sungrow_unit)

    state = hass.states.get(_entity_id(hass))
    assert state is not None
    assert state.state == "0.0"


async def test_zeros_on_an_entry_that_never_saw_the_tracker_make_nothing(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    _mppt3(sungrow_unit, 0, 0)
    entry = await _set_up(hass, sungrow_unit)

    assert CONF_SEEN_TRACKERS not in entry.data
    assert not any(
        e.unique_id.endswith("mppt3_voltage")
        for e in er.async_get(hass).entities.values()
        if e.platform == DOMAIN
    )


async def test_the_sentinel_still_means_absent_for_a_kept_tracker(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    _mppt3(sungrow_unit, 0xFFFF, 0xFFFF)
    entry = await _set_up(hass, sungrow_unit, **{CONF_SEEN_TRACKERS: ["mppt3"]})

    assert entry.data[CONF_SEEN_TRACKERS] == ["mppt3"]
    assert not any(
        e.unique_id.endswith("mppt3_voltage")
        for e in er.async_get(hass).entities.values()
        if e.platform == DOMAIN
    )


def test_keeping_a_tracker_does_not_reload_the_entry() -> None:
    entry = MockConfigEntry(domain=DOMAIN, data=ENTRY_DATA)
    kept = MockConfigEntry(
        domain=DOMAIN, data={**ENTRY_DATA, CONF_SEEN_TRACKERS: ["mppt3"]}
    )
    assert build_inputs(entry) == build_inputs(kept)
