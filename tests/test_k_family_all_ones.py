"""An SH5K's all-ones words are no value; another model's -1 W is a reading.

ScotchlineHome's SH5K-30 with a battery and no meter answers 0xFFFF at 5214,
5601-5608 and 5631, and 0xFFFF at 5242, in all three of its diagnoses (#844).
Its third reading, on 1.2.0b3, shows what that did: -1 W of battery power,
-1 W on the meter, -0.1 A and 655.35 Hz, with 13022 at 41 W and 13001's
charging bit set (11).
"""

from __future__ import annotations

from modbus_connection.mock import MockModbusUnit
import pytest

from sungrow_modbus import Capability
from sungrow_modbus.hybrid_inverter.device import SungrowInverter

SH5K_30 = 0x0D0C
SH10RT = 0x0E03

#: Protocol addresses of the words that answer all ones: 5214-5215, 5242,
#: 5601-5608 and 5631.
ALL_ONES = (5213, 5214, 5241, *range(5600, 5608), 5630)


async def _inverter(unit: MockModbusUnit, code: int) -> SungrowInverter:
    unit.input[4999] = code
    for address in ALL_ONES:
        unit.input[address] = 0xFFFF
    unit.input[13021] = 41  # 13022, the battery power's magnitude
    unit.input[13000] = 11  # 13001: charging (0x02), and no discharging bit
    inverter = SungrowInverter(unit)
    await inverter.identity.async_update()
    await inverter.async_update()
    return inverter


async def test_an_sh5k_reads_all_ones_as_no_value(sungrow_unit: MockModbusUnit) -> None:
    inverter = await _inverter(sungrow_unit, SH5K_30)
    for name in (
        "battery_power",
        "meter_active_power",
        "meter_phase_a_active_power",
        "meter_phase_b_active_power",
        "meter_phase_c_active_power",
        "battery_current",
        "grid_frequency",
    ):
        assert inverter.field(name) is None, name
    # 13022 signed by 13001 stands in for 5214: 41 W of charge.
    assert inverter.derived._battery_discharge_w() == -41.0
    assert Capability.METER_DIRECT not in inverter.capabilities()


async def test_another_model_keeps_its_minus_one_watt(
    sungrow_unit: MockModbusUnit,
) -> None:
    """On an SH10RT -1 W is a reading; only 655.35 Hz is absence everywhere."""
    inverter = await _inverter(sungrow_unit, SH10RT)
    assert inverter.field("battery_power") == -1
    assert inverter.field("meter_phase_a_active_power") == -1
    assert inverter.field("battery_current") == pytest.approx(-0.1)
    assert inverter.field("grid_frequency") is None
    assert Capability.METER_DIRECT in inverter.capabilities()
