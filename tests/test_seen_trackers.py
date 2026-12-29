"""A tracker the entry has seen carry a string survives a setup after dark (T-271).

#831: an update after dark reloaded an SH15T's entry while MPPT3 read 0 V and
0 A, and the probe read that as no third tracker until sunrise.
"""

from __future__ import annotations

from typing import Any
from unittest.mock import patch

from modbus_connection.mock import MockModbusUnit
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus.capability_test import (
    PLAUSIBILITY_KEY,
    PLAUSIBILITY_VERSION,
)
from custom_components.sungrow_modbus.const import CONF_SEEN_TRACKERS, DOMAIN
from custom_components.sungrow_modbus.entry_setup import build_inputs
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from sungrow_modbus.capability_test.plausibility import Plausibility
from sungrow_modbus.hybrid_inverter.registers import InverterFastInput

from .conftest import SERIAL
from .flow_helpers import ENTRY_DATA

VOLTAGE = InverterFastInput.__dict__["mppt3_voltage"].address
CURRENT = InverterFastInput.__dict__["mppt3_current"].address


def _mppt3(unit: MockModbusUnit, volts_tenths: int, amps_tenths: int) -> None:
    unit.input[VOLTAGE] = volts_tenths
    unit.input[CURRENT] = amps_tenths


async def _set_up(
    hass: HomeAssistant,
    unit: MockModbusUnit,
    entry_id: str | None = None,
    **data: object,
) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={**ENTRY_DATA, **data},
        unique_id=SERIAL,
        title="SH10RT",
        entry_id=entry_id,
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


def _saved_readings(entry_id: str, **counts: int) -> dict[str, Any]:
    """Return the store a release before the list of seen trackers left."""
    readings = Plausibility()
    check = next(c for c in readings.checks if c.name == "mppt3 carries a string")
    check.load(counts)
    return {
        f"{PLAUSIBILITY_KEY}.{entry_id}": {
            "version": PLAUSIBILITY_VERSION,
            "data": {"firmware": "another", "state": readings.as_dict()},
        }
    }


@pytest.mark.parametrize(
    ("counts", "made"),
    [({"live": 434}, True), ({"idle": 434}, False), ({"dark": 434}, False)],
)
async def test_the_saved_daylight_readings_count_as_seen(
    hass: HomeAssistant,
    hass_storage: dict[str, Any],
    sungrow_unit: MockModbusUnit,
    counts: dict[str, int],
    made: bool,
) -> None:
    """#831 again: an update from 1.0.8 to 1.0.11 installed after dark."""
    hass_storage.update(_saved_readings("tracker", **counts))
    _mppt3(sungrow_unit, 0, 0)
    entry = await _set_up(hass, sungrow_unit, entry_id="tracker")

    assert (entry.data.get(CONF_SEEN_TRACKERS) == ["mppt3"]) is made
    assert made is any(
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
