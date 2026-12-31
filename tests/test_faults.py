"""The fault and alarm words, and the entities that report them.

Appendix 4 names about two hundred flags across fifteen U32s. These tests hold
the table to the shape the specification gives it, hold the decoding to the
one reading with a flag set that the diagnoses contain, and check that the
entities say what is set rather than a number nobody can read.
"""

from __future__ import annotations

from unittest.mock import patch

from modbus_connection.mock import MockModbusUnit
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus.const import CONF_ENTITY_IDS, ENTITY_IDS_NEW
from homeassistant.core import HomeAssistant
from sungrow_modbus import SungrowInverter
from sungrow_modbus.hybrid_inverter.faults import (
    BY_FIELD,
    FAULT_WORDS,
    UNAVAILABLE,
    active,
    reported,
)
from sungrow_modbus.hybrid_inverter.registers import InverterFaults

from .flow_helpers import setup_inverter_entry


def test_fifteen_adjacent_words_from_13050() -> None:
    """One read of thirty registers, and every word where the table says."""
    assert len(FAULT_WORDS) == 15
    fields = [getattr(InverterFaults, word.field) for word in FAULT_WORDS]
    assert [field.address for field in fields] == list(range(13049, 13079, 2))
    for word, field in zip(FAULT_WORDS, fields, strict=True):
        assert field.word_order == "little", word.field
        assert all(0 <= bit < 32 for bit in word.bits), word.field


def test_no_reserved_bit_is_named() -> None:
    for word in FAULT_WORDS:
        assert "Reserved" not in word.bits.values(), word.field
    assert BY_FIELD["bms_fault_2"].bits == {}


def test_the_reading_with_a_flag_set_decodes_to_the_meter_alarm() -> None:
    """The slave at fwitten has no meter, and its inverter alarm says so.

    It read 0x4000 in the high word, on its cable and through its dongle.
    Low word first, that is bit 30.
    """
    assert active("inverter_alarm", 0x4000 << 16) == ("Meter Communication Alarm",)


def test_reserved_bits_set_are_not_reported() -> None:
    """The high word of BMS alarm 2 reads 0xFFFF on every cable diagnosed."""
    assert active("bms_alarm_2", 0xFFFF0000) == ()
    assert reported("alarm", {"bms_alarm_2": 0xFFFF0000}) is False


def test_unavailable_and_unread_are_not_all_clear() -> None:
    assert active("grid_side_fault", UNAVAILABLE) is None
    assert active("grid_side_fault", None) is None
    assert reported("fault", {}) is None


def test_a_label_on_several_bits_is_listed_once() -> None:
    """System fault 2 bits 4-6 are all "Device Abnormality"."""
    assert active("system_fault_2", 0b1110000) == ("Device Abnormality",)


async def _setup(hass: HomeAssistant, unit: MockModbusUnit) -> MockConfigEntry:
    return await setup_inverter_entry(
        hass, unit, data={CONF_ENTITY_IDS: ENTITY_IDS_NEW}
    )


async def test_a_quiet_inverter_reports_nothing(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    for address in range(13049, 13079):
        sungrow_unit.input[address] = 0
    await _setup(hass, sungrow_unit)

    state = hass.states.get("sensor.sh10rt_active_grid_side_faults")
    assert state.state == "0"
    assert state.attributes["active"] == []
    assert hass.states.get("binary_sensor.sh10rt_fault_reported").state == "off"
    assert hass.states.get("binary_sensor.sh10rt_any_alarm").state == "off"


async def test_a_set_flag_is_counted_named_and_reported(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    for address in range(13049, 13079):
        sungrow_unit.input[address] = 0
    # Grid-side fault bits 0 and 8, low word first: register 13052 = 0x0101.
    sungrow_unit.input[13051] = 0x0101
    await _setup(hass, sungrow_unit)

    state = hass.states.get("sensor.sh10rt_active_grid_side_faults")
    assert state.state == "2"
    assert state.attributes["active"] == ["Grid Overvoltage", "Grid Power Outage"]
    assert hass.states.get("binary_sensor.sh10rt_fault_reported").state == "on"
    # A fault is not an alarm.
    assert hass.states.get("binary_sensor.sh10rt_any_alarm").state == "off"


async def test_an_inverter_in_fault_reports_one_with_every_word_at_0(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """#840: a grid overvoltage put an MG6RL in Fault, and no word said so."""
    for address in range(13049, 13079):
        sungrow_unit.input[address] = 0
    sungrow_unit.input[12999] = 0x5500
    await _setup(hass, sungrow_unit)

    assert hass.states.get("binary_sensor.sh10rt_fault_reported").state == "on"
    assert hass.states.get("binary_sensor.sh10rt_any_alarm").state == "off"
    assert hass.states.get("sensor.sh10rt_active_grid_side_faults").state == "0"


async def test_an_unread_word_is_not_cleared_by_the_running_state(
    sungrow_unit: MockModbusUnit,
) -> None:
    inverter = SungrowInverter(sungrow_unit)
    await inverter.async_update()
    derived = inverter.derived
    values = {"running_state_raw": 0x0040}
    with patch.object(type(derived), "_value", lambda _self, name: values.get(name)):
        assert derived.fault_reported is None
        values["running_state_raw"] = 0x0100
        assert derived.fault_reported is True
