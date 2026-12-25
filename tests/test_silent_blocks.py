"""A block the inverter never answers is given up, and the owner asked for a diagnosis.

Firmware that stays silent on a block instead of refusing it is learned while
polling (`sungrow_modbus.device.RefusalMemory`); `silent_blocks` tells the
owner which blocks, on which firmware, and that a diagnosis lets the next
release gate that firmware from the start (#824, PR #823).
"""

from __future__ import annotations

from unittest.mock import patch

from modbus_connection import ModbusTimeoutError
from modbus_connection.mock import MockModbusUnit
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus.const import CONF_UNIT_ID, DOMAIN
from custom_components.sungrow_modbus.silent_blocks import DIAGNOSIS_URL, issue_id
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir

from .conftest import SERIAL, encode_string

ENTRY_DATA = {CONF_HOST: "127.0.0.1", CONF_PORT: 5020, CONF_UNIT_ID: 1}

#: Protocol address of 13200, the second meter channel.
METER_CHANNEL_2 = 13199

#: Firmware no table names, so nothing gates 13200 in advance.
FIRMWARE = "SAPPHIRE-H_01011.99.99"


async def _setup(hass: HomeAssistant, unit: MockModbusUnit) -> MockConfigEntry:
    unit.input[2581] = encode_string(FIRMWARE, 11)  # 2582, the string gates read
    entry = MockConfigEntry(
        domain=DOMAIN, data=ENTRY_DATA, unique_id=SERIAL, title="SH10RT"
    )
    entry.add_to_hass(hass)
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit",
        return_value=unit,
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    return entry


async def test_a_silent_block_is_given_up_with_one_issue_asking_for_a_diagnosis(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    sungrow_unit.fail_read(
        METER_CHANNEL_2,
        ModbusTimeoutError("Response timeout after 10.0 seconds"),
        register_type="input",
    )
    entry = await _setup(hass, sungrow_unit)
    coordinator = entry.runtime_data.coordinator_for("meter_channel_2")
    for _poll in range(3):
        await coordinator.async_refresh()
        await hass.async_block_till_done()

    issue = ir.async_get(hass).async_get_issue(DOMAIN, issue_id(entry))
    assert issue is not None
    assert issue.translation_key == "silent_blocks"
    assert issue.severity is ir.IssueSeverity.WARNING
    assert not issue.is_fixable
    assert issue.learn_more_url == DIAGNOSIS_URL
    assert issue.translation_placeholders == {
        "name": "SH10RT",
        "firmware": FIRMWARE,
        "blocks": "meter_channel_2",
    }

    asked: list[int] = []
    read = sungrow_unit.read_input_registers

    async def recording(address: int, count: int) -> list[int]:
        asked.append(address)
        return await read(address, count)

    with patch.object(sungrow_unit, "read_input_registers", recording):
        await coordinator.async_refresh()
        await hass.async_block_till_done()
    assert METER_CHANNEL_2 not in asked


async def test_a_reload_asks_again_and_clears_the_issue(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    sungrow_unit.fail_read(
        METER_CHANNEL_2, ModbusTimeoutError("no answer"), register_type="input"
    )
    entry = await _setup(hass, sungrow_unit)
    coordinator = entry.runtime_data.coordinator_for("meter_channel_2")
    for _poll in range(3):
        await coordinator.async_refresh()
        await hass.async_block_till_done()
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id(entry)) is not None

    sungrow_unit.fail_read(METER_CHANNEL_2, None, register_type="input")
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit",
        return_value=sungrow_unit,
    ):
        assert await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id(entry)) is None


async def test_a_block_that_answers_raises_nothing(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    entry = await _setup(hass, sungrow_unit)
    coordinator = entry.runtime_data.coordinator_for("meter_channel_2")
    for _poll in range(4):
        await coordinator.async_refresh()
        await hass.async_block_till_done()
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id(entry)) is None
