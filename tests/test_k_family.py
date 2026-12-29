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
