"""Register 13080, the External EMS heartbeat, as a number on watched firmware.

A countdown: the inverter leaves External EMS or VPP by itself when it runs
out, and drops a word written in any other mode (wiki: register-13080).
"""

from __future__ import annotations

from unittest.mock import patch

from modbus_connection.mock import MockModbusUnit
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus.const import CONF_UNIT_ID, DOMAIN
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry as er
from sungrow_modbus.hybrid_inverter.capabilities import Capability, resolve

from .conftest import SERIAL, encode_string

#: Protocol addresses, one below the register numbers.
EMS_MODE_ADDRESS = 13049
HEARTBEAT_ADDRESS = 13079
INVERTER_FIRMWARE_ADDRESS = 13249
WATCHED = "SAPPHIRE-H_B001.V000.P020"
UNWATCHED = "PEARL-H_B000.V000.P071"
SELF_CONSUMPTION, FORCED, EXTERNAL_EMS, VPP = 0, 2, 3, 4


def _entry(hass: HomeAssistant) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={CONF_HOST: "127.0.0.1", CONF_PORT: 5020, CONF_UNIT_ID: 1},
        unique_id=SERIAL,
        title="SH10RT",
    )
    entry.add_to_hass(hass)
    return entry


async def _load(
    hass: HomeAssistant,
    unit: MockModbusUnit,
    entry: MockConfigEntry,
    mode: int,
    firmware: str,
) -> None:
    unit.input[INVERTER_FIRMWARE_ADDRESS] = encode_string(firmware, 15)
    unit.holding[EMS_MODE_ADDRESS] = mode
    unit.holding[HEARTBEAT_ADDRESS] = 17
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit", return_value=unit
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()


async def _setup(
    hass: HomeAssistant, unit: MockModbusUnit, mode: int, firmware: str = WATCHED
) -> None:
    await _load(hass, unit, _entry(hass), mode, firmware)


def _entity_id(
    hass: HomeAssistant, domain: str, key: str = "ems_heartbeat"
) -> str | None:
    return er.async_get(hass).async_get_entity_id(domain, DOMAIN, f"{SERIAL}_{key}")


async def _set(hass: HomeAssistant, seconds: float) -> None:
    await hass.services.async_call(
        "number",
        "set_value",
        {"entity_id": _entity_id(hass, "number"), "value": seconds},
        blocking=True,
    )


def test_the_control_needs_the_watched_firmware_and_a_battery() -> None:
    battery = frozenset({Capability.BATTERY})
    assert Capability.EMS_HEARTBEAT_CONTROL in resolve(1, battery, WATCHED)
    assert Capability.EMS_HEARTBEAT_CONTROL not in resolve(1, frozenset(), WATCHED)
    assert Capability.EMS_HEARTBEAT_CONTROL not in resolve(1, battery, UNWATCHED)


async def test_watched_firmware_gets_the_number_and_no_sensor(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    await _setup(hass, sungrow_unit, EXTERNAL_EMS)

    assert _entity_id(hass, "sensor") is None
    state = hass.states.get(_entity_id(hass, "number"))
    assert float(state.state) == 17
    assert state.attributes["unit_of_measurement"] == "s"
    assert (state.attributes["min"], state.attributes["max"]) == (1, 1000)


@pytest.mark.parametrize("firmware", [WATCHED, UNWATCHED])
async def test_the_sensor_of_an_earlier_release_goes_once_the_number_is_there(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit, firmware: str
) -> None:
    """It stayed on the device page, unavailable, beside the number's name."""
    entry = _entry(hass)
    left = er.async_get(hass).async_get_or_create(
        "sensor", DOMAIN, f"{SERIAL}_ems_heartbeat", config_entry=entry
    )
    await _load(hass, sungrow_unit, entry, EXTERNAL_EMS, firmware)

    # Where nobody watched a write the sensor is still the one to show it.
    expected = None if firmware == WATCHED else left.entity_id
    assert _entity_id(hass, "sensor") == expected
    assert (_entity_id(hass, "number") is None) == (firmware != WATCHED)


async def test_other_firmware_keeps_the_read_only_sensor(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    await _setup(hass, sungrow_unit, EXTERNAL_EMS, UNWATCHED)

    assert _entity_id(hass, "number") is None
    assert float(hass.states.get(_entity_id(hass, "sensor")).state) == 17


@pytest.mark.parametrize("mode", [EXTERNAL_EMS, VPP])
async def test_seconds_go_to_the_register_as_they_are(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit, mode: int
) -> None:
    await _setup(hass, sungrow_unit, mode)

    await _set(hass, 600)

    assert sungrow_unit.holding[HEARTBEAT_ADDRESS] == 600


@pytest.mark.parametrize("mode", [SELF_CONSUMPTION, FORCED])
async def test_it_is_refused_where_the_inverter_would_drop_it(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit, mode: int
) -> None:
    await _setup(hass, sungrow_unit, mode)

    with pytest.raises(ServiceValidationError) as raised:
        await _set(hass, 600)

    assert raised.value.translation_key == "ems_heartbeat_mode"
    assert raised.value.translation_placeholders["mode_entity"] == _entity_id(
        hass, "select", "ems_mode"
    )
    assert sungrow_unit.holding[HEARTBEAT_ADDRESS] == 17


async def test_a_mode_set_since_the_last_poll_is_read_before_refusing(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """Another client may have chosen External EMS a second ago."""
    await _setup(hass, sungrow_unit, SELF_CONSUMPTION)
    sungrow_unit.holding[EMS_MODE_ADDRESS] = EXTERNAL_EMS

    await _set(hass, 600)

    assert sungrow_unit.holding[HEARTBEAT_ADDRESS] == 600
