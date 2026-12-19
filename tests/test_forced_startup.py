"""Register 13017 as a switch, and register 31213 as an on/off sensor.

13017 is a switch, watched on P023 (bar12) and P020 (the maintainer's):
0xAA wakes an inverter in low-SoC standby and keeps it running, 0x55 sends
it back, and every other
word is refused -- the factory 0 included. The switch, *Low-SoC standby*, is on
where the inverter may go into that standby (0x55 and the factory 0) and off
where it stays awake (0xAA); it is created only on firmware where a start was
watched. 31213 holds a setting both ways round in the diagnoses, so it is
decoded, and its number stays only for legacy history.
"""

from __future__ import annotations

from typing import Any
from unittest.mock import patch

from modbus_connection.mock import MockModbusUnit
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus.const import CONF_UNIT_ID, DOMAIN
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from sungrow_modbus import SungrowInverter
from sungrow_modbus.hybrid_inverter import capabilities
from sungrow_modbus.hybrid_inverter.capabilities import Capability, resolve

from .conftest import SERIAL, encode_string

ENTRY_DATA = {CONF_HOST: "127.0.0.1", CONF_PORT: 5020, CONF_UNIT_ID: 1}

#: Protocol addresses, one below the register numbers 13017 and 31213.
FORCED_STARTUP_ADDRESS = 13016
APL_SHUTDOWN_ADDRESS = 31212
INVERTER_FIRMWARE_ADDRESS = 13249
FIRMWARE = "SAPPHIRE-H_B001.V000.P023"


async def _setup(hass: HomeAssistant, unit: MockModbusUnit) -> MockConfigEntry:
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


def _entity_id(hass: HomeAssistant, domain: str, key: str) -> str | None:
    return er.async_get(hass).async_get_entity_id(domain, DOMAIN, f"{SERIAL}_{key}")


# -- 13017 ------------------------------------------------------------------


KEY = "low_soc_standby"
UNCONFIRMED = "SAPPHIRE-H_B001.V000.P021"


def test_the_watched_firmwares_are_confirmed_to_start_on_13017() -> None:
    # The SH-RT's from raw notes, the SH-T's P038 from BiergitKraft's
    # capability test (2026-11-30).
    assert capabilities.CONFIRMED_ON_FIRMWARE[Capability.FORCED_STARTUP_CONTROL] == (
        frozenset(
            {
                "SAPPHIRE-H_B001.V000.P020",
                "SAPPHIRE-H_B001.V000.P022",
                FIRMWARE,
                "PEARL-H_B001.V001.P038",
            }
        )
    )


def test_a_confirmed_firmware_grants_the_switch_only_where_13017_answers() -> None:
    answered = resolve(1, frozenset({Capability.FORCED_STARTUP}), FIRMWARE)
    silent = resolve(1, frozenset(), FIRMWARE)
    other = resolve(1, frozenset({Capability.FORCED_STARTUP}), UNCONFIRMED)

    assert Capability.FORCED_STARTUP_CONTROL in answered
    assert Capability.FORCED_STARTUP_CONTROL not in silent
    assert Capability.FORCED_STARTUP_CONTROL not in other


async def test_no_switch_and_no_raw_sensor_on_unconfirmed_firmware(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    sungrow_unit.input[INVERTER_FIRMWARE_ADDRESS] = encode_string(UNCONFIRMED, 15)
    await _setup(hass, sungrow_unit)

    assert _entity_id(hass, "switch", KEY) is None
    assert _entity_id(hass, "sensor", "forced_startup_under_low_soc_raw") is None


@pytest.mark.parametrize(("word", "expected"), [(0, "on"), (0x55, "on"), (0xAA, "off")])
async def test_the_switch_reads_the_factory_0_as_standby_allowed(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit, word: int, expected: str
) -> None:
    sungrow_unit.input[INVERTER_FIRMWARE_ADDRESS] = encode_string(FIRMWARE, 15)
    sungrow_unit.holding[FORCED_STARTUP_ADDRESS] = word
    await _setup(hass, sungrow_unit)
    switch_id = _entity_id(hass, "switch", KEY)
    assert switch_id is not None

    assert hass.states.get(switch_id).state == expected


async def test_no_switch_where_13017_reads_unavailable(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    sungrow_unit.input[INVERTER_FIRMWARE_ADDRESS] = encode_string(FIRMWARE, 15)
    sungrow_unit.holding[FORCED_STARTUP_ADDRESS] = 0xFFFF
    await _setup(hass, sungrow_unit)

    assert _entity_id(hass, "switch", KEY) is None


async def test_on_writes_0x55_and_off_writes_0xaa(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    sungrow_unit.input[INVERTER_FIRMWARE_ADDRESS] = encode_string(FIRMWARE, 15)
    sungrow_unit.holding[FORCED_STARTUP_ADDRESS] = 0
    written: list[Any] = []
    sungrow_unit.on_write(
        lambda event: (
            written.extend(event.values)
            if event.address == FORCED_STARTUP_ADDRESS
            else None
        )
    )
    await _setup(hass, sungrow_unit)
    switch_id = _entity_id(hass, "switch", KEY)
    assert switch_id is not None

    await hass.services.async_call(
        "switch", "turn_on", {"entity_id": switch_id}, blocking=True
    )
    await hass.services.async_call(
        "switch", "turn_off", {"entity_id": switch_id}, blocking=True
    )

    assert written == [0x55, 0xAA]
    assert all(word != 0 for word in written)


async def test_the_switch_it_replaced_is_removed(
    hass: HomeAssistant,
    sungrow_unit: MockModbusUnit,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """It meant the opposite: kept, it would turn an automation around."""
    sungrow_unit.input[INVERTER_FIRMWARE_ADDRESS] = encode_string(FIRMWARE, 15)
    entry = await _setup(hass, sungrow_unit)
    er.async_get(hass).async_get_or_create(
        "switch",
        DOMAIN,
        f"{SERIAL}_forced_startup_under_low_soc",
        config_entry=entry,
    )
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit",
        return_value=sungrow_unit,
    ):
        assert await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()

    assert _entity_id(hass, "switch", "forced_startup_under_low_soc") is None
    assert _entity_id(hass, "switch", KEY) is not None
    assert "replaced by the switch Low-SoC standby" in caplog.text


# -- 31213 ------------------------------------------------------------------


@pytest.mark.parametrize(
    ("word", "expected"), [(0xAA, True), (0x55, False), (0, None), (0xFFFF, None)]
)
async def test_31213_decodes_to_a_flag(
    sungrow_unit: MockModbusUnit, word: int, expected: bool | None
) -> None:
    sungrow_unit.holding[APL_SHUTDOWN_ADDRESS] = word
    inverter = SungrowInverter(sungrow_unit)
    await inverter.async_update()

    assert inverter.derived.apl_shutdown_at_zero is expected


async def test_31213_is_an_on_off_sensor_and_its_number_is_legacy_only(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    sungrow_unit.holding[APL_SHUTDOWN_ADDRESS] = 0xAA
    await _setup(hass, sungrow_unit)
    flag = _entity_id(hass, "binary_sensor", "apl_shutdown_at_zero")

    assert flag is not None
    assert hass.states.get(flag).state == "on"
    assert _entity_id(hass, "sensor", "apl_shutdown_at_zero_raw") is None


@pytest.mark.parametrize(
    ("word", "soc", "minimum", "pv", "expected"),
    [
        (0x0008, 0.3, 10.0, 0.0, True),
        (0x1400, 12.0, 10.0, None, True),  # the dongle's Standby, within 5 %
        (0x0040, 0.3, 10.0, 0.0, False),  # running
        (0x0008, 40.0, 10.0, 0.0, False),  # a standby that is not low-SoC
        (0x0008, 0.3, 10.0, 600.0, False),  # the sun would wake it
        (0x0008, None, 10.0, 0.0, False),
    ],
)
def test_low_soc_standby_is_what_the_forced_startup_needs(
    word: int, soc: float | None, minimum: float, pv: float | None, expected: bool
) -> None:
    from sungrow_modbus.capability_test import low_soc_standby

    assert low_soc_standby(word, soc, minimum, pv) is expected


def test_the_forced_startup_is_awaited_until_a_kept_run_establishes_it() -> None:
    from sungrow_modbus.capability_test import ledger

    assert ledger.forced_startup_awaited(None)
    assert ledger.forced_startup_awaited({"summary": {}})
    done = {"summary": {ledger.FORCED_STARTUP_CHECK: {"established": True}}}
    assert not ledger.forced_startup_awaited(done)
