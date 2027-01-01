"""An SH5K-30, the first K family machine read: what its entry is made of.

It never answers 5720-5746, the backup output with the meter's phases, and
reports its battery's limits as 0xFFFF (ScotchlineHome's, #786).
"""

from __future__ import annotations

from modbus_connection import ModbusTimeoutError
from modbus_connection.mock import MockModbusUnit

from custom_components.sungrow_modbus.const import DOMAIN
from custom_components.sungrow_modbus.silent_blocks import issue_id
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er, issue_registry as ir
from sungrow_modbus import Capability

from .conftest import SERIAL, encode_string
from .flow_helpers import setup_inverter_entry


async def test_the_battery_is_there_and_the_silent_block_is_not(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    sungrow_unit.input[2581] = encode_string("LCD_SH5K-30_V01_V01_U", 11)
    sungrow_unit.fail_read(5719, ModbusTimeoutError("no answer"), register_type="input")
    for address in (33046, 33047):
        sungrow_unit.holding[address] = 0xFFFF
    entry = await setup_inverter_entry(hass, sungrow_unit)

    for _poll in range(3):
        await entry.runtime_data.coordinator_for("fast_input").async_refresh()
        await hass.async_block_till_done()

    registry = er.async_get(hass)

    def entity(domain: str, key: str) -> str | None:
        return registry.async_get_entity_id(domain, DOMAIN, f"{SERIAL}_{key}")

    voltage = entity("sensor", "battery_voltage")
    assert voltage is not None
    assert float(hass.states.get(voltage).state) > 0
    assert entity("number", "battery_forced_charge_discharge_power") is not None
    assert entity("sensor", "backup_phase_a_power") is None
    assert entity("sensor", "backup_frequency") is None
    # Measured, so nobody is asked for a diagnosis.
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id(entry)) is None
    limit = entity("number", "battery_max_charge_power")
    assert limit is not None
    assert hass.states.get(limit).state == "unknown"


async def test_without_a_battery_the_silent_battery_blocks_cost_only_themselves(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """Two SH5K-V13 without a battery never answer the battery's settings.

    The EMS mode and the feed-in limit stay, and the owner is asked nothing
    (electric-node's and Wayne's, #786).
    """
    sungrow_unit.input[2581] = encode_string("LCD_SH5K-V13_V40", 11)
    for address in (13019, 13020, 13021, 13022, 13023, 13024):
        sungrow_unit.input[address] = 0
    for address in (33046, 33148, 33150, 33178, 33206):
        sungrow_unit.fail_read(address, ModbusTimeoutError("no answer"))
    entry = await setup_inverter_entry(hass, sungrow_unit)
    runtime = entry.runtime_data
    assert Capability.BATTERY not in runtime.capabilities

    for _poll in range(3):
        for name in ("fast_holding", "forced_charging"):
            await runtime.coordinator_for(name).async_refresh()
            await hass.async_block_till_done()

    device = runtime.inverter_coordinator.device
    assert device.silent_components == {
        "battery_power_limits",
        "battery_start_power",
        "discharge_weekday",
        "discharge_weekend",
        "forced_charging",
    }
    assert device.field("export_power_limit") is not None
    assert device.field("ems_mode_selection_raw") is not None
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id(entry)) is None


async def test_with_a_battery_its_silent_blocks_are_reported(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    sungrow_unit.fail_read(33046, ModbusTimeoutError("no answer"))
    entry = await setup_inverter_entry(hass, sungrow_unit)
    for _poll in range(3):
        await entry.runtime_data.coordinator_for("fast_holding").async_refresh()
        await hass.async_block_till_done()
    issue = ir.async_get(hass).async_get_issue(DOMAIN, issue_id(entry))
    assert issue is not None
    assert issue.translation_placeholders is not None
    assert issue.translation_placeholders["blocks"] == "battery_power_limits"
