"""A WiNet-S that passes on few registers costs only those registers.

An anonymous SH8.0RT-20 (#786, anon-733159): its dongle refuses the fourth
tracker, the grid frequency and the battery current, each read alone, with
exception 0x00. They sat in one component with the live values and the battery
voltage, so the entry had neither live power nor a battery.
"""

from __future__ import annotations

import json
from pathlib import Path

from modbus_connection import ModbusExceptionError
from modbus_connection.mock import MockModbusUnit

from custom_components.sungrow_modbus.const import DOMAIN
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from sungrow_modbus import Capability

from .conftest import SERIAL
from .flow_helpers import setup_inverter_entry

DOCUMENT = (
    Path(__file__).parents[1]
    / "device-diagnosis/results/inverter"
    / "sh80rt-20-3p-anonymous-anon-733159-battery-sungrow-direct-lan.json"
)

#: Input reads it refused in 3 of 3 rounds, by protocol address. 5631 answers
#: inside a longer read, so the dump holds a word for it.
REFUSED = (5114, 5213, 5241, 5630, 13199, 13249, 13264, 13279)


def _as_that_house(unit: MockModbusUnit) -> None:
    """Give the unit the house's own live words, and its refusals."""
    words = json.loads(DOCUMENT.read_text(encoding="utf-8"))["register_dump"]["input"]
    for address, word in words.items():
        live = 5000 <= int(address) < 5700 or 12999 <= int(address) < 13100
        if live and word is not None:
            unit.input[int(address)] = word
    for address in REFUSED:
        unit.fail_read(address, ModbusExceptionError(0), register_type="input")


async def test_its_live_values_and_its_battery_are_there(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    _as_that_house(sungrow_unit)
    entry = await setup_inverter_entry(hass, sungrow_unit)
    runtime = entry.runtime_data
    assert Capability.BATTERY in runtime.capabilities

    registry = er.async_get(hass)

    def state(key: str) -> str:
        entity_id = registry.async_get_entity_id("sensor", DOMAIN, f"{SERIAL}_{key}")
        assert entity_id is not None, key
        shown = hass.states.get(entity_id)
        assert shown is not None, key
        return shown.state

    assert float(state("battery_voltage")) == 193.5
    for key in ("mppt1_voltage", "phase_a_voltage", "total_active_power"):
        float(state(key))
    assert state("grid_frequency") == "unavailable"

    # After three polls the refused ones are no longer asked.
    for _poll in range(3):
        await runtime.coordinator_for("fast_input").async_refresh()
        await hass.async_block_till_done()
    asked: list[int] = []
    read = sungrow_unit.read_input_registers

    async def recording(address: int, count: int) -> list[int]:
        asked.append(address)
        return await read(address, count)

    sungrow_unit.read_input_registers = recording  # type: ignore[method-assign]
    await runtime.coordinator_for("fast_input").async_refresh()
    await hass.async_block_till_done()
    assert asked
    assert not {5114, 5213, 5241, 5630} & set(asked)
    assert float(state("battery_voltage")) == 193.5
