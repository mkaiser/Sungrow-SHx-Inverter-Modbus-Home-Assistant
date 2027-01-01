"""What the capability test refuses to run on, one reading at a time.

In Home Assistant these refusals are all that stands between a button press
and the writes, so a reading that is missing must refuse as a wrong one does.
"""

from __future__ import annotations

from typing import Any

from modbus_connection.mock import MockModbusUnit
import pytest

from sungrow_modbus import SungrowInverter
from sungrow_modbus.capability_test import CapabilityTest, Options
from sungrow_modbus.capability_test.records import Guard
from sungrow_modbus.capability_test.thresholds import MIN_PV_W, SOC_MARGIN
from sungrow_modbus.hybrid_inverter.capabilities import Capability

from .conftest import FakeClock

RUNNING = 0x0000
STANDBY = 0x0008

WORKING: dict[str, Any] = {
    "running_state_raw": RUNNING,
    "total_dc_power": MIN_PV_W,
    "battery_level": 50.0,
}
ASLEEP: dict[str, Any] = {
    "running_state_raw": STANDBY,
    "total_dc_power": MIN_PV_W - 1,
    "battery_level": 5.0 + SOC_MARGIN,
    "battery_min_soc": 5.0,
}


def _run(unit: MockModbusUnit, readings: dict[str, Any], **options: Any) -> Any:
    run = CapabilityTest(
        SungrowInverter(unit), options=Options(**options), clock=FakeClock()
    )
    run.capabilities = frozenset({Capability.BATTERY, Capability.FORCED_STARTUP})
    run._value = readings.get  # type: ignore[method-assign]
    run._shown = readings.get  # type: ignore[method-assign]
    return run


def test_a_working_inverter_passes_at_the_least_sun(
    full_unit: MockModbusUnit,
) -> None:
    _run(full_unit, WORKING)._guards()


@pytest.mark.parametrize(
    ("missing", "code", "said"),
    [
        ("running_state_raw", 1, "did not report a running state"),
        ("total_dc_power", 2, "The PV power did not read"),
        ("battery_level", 2, "did not report its state of charge"),
    ],
)
def test_a_reading_that_is_missing_refuses_the_run(
    full_unit: MockModbusUnit, missing: str, code: int, said: str
) -> None:
    run = _run(full_unit, {**WORKING, missing: None})

    with pytest.raises(Guard, match=said) as refused:
        run._guards()

    assert refused.value.code == code


def test_an_inverter_without_a_battery_needs_no_state_of_charge(
    full_unit: MockModbusUnit,
) -> None:
    run = _run(full_unit, {**WORKING, "battery_level": None})
    run.capabilities = frozenset()

    run._guards()


def test_low_soc_standby_passes_up_to_its_margin(full_unit: MockModbusUnit) -> None:
    _run(full_unit, ASLEEP, forced_startup=True)._guards()
    # No PV reading at all is what a sleeping inverter may give.
    _run(full_unit, {**ASLEEP, "total_dc_power": None}, forced_startup=True)._guards()


@pytest.mark.parametrize(
    ("change", "said"),
    [
        ({"running_state_raw": None}, "'no state' rather than standby"),
        ({"running_state_raw": 0x7777}, "'0x7777' rather than standby"),
        ({"battery_level": None}, "did not read"),
        ({"battery_min_soc": None}, "did not read"),
        ({"total_dc_power": MIN_PV_W}, "the sun would wake"),
    ],
)
def test_anything_unknown_about_the_standby_refuses_the_forced_startup(
    full_unit: MockModbusUnit, change: dict[str, Any], said: str
) -> None:
    run = _run(full_unit, {**ASLEEP, **change}, forced_startup=True)

    with pytest.raises(Guard, match=said):
        run._guards()


def test_the_pack_s_own_limit_counts_only_where_a_sungrow_pack_answered(
    full_unit: MockModbusUnit,
) -> None:
    """An SBR096 takes more than this BMS current says; another pack may not."""
    readings = {
        "battery_capacity_high_precision": 9.6,
        "bms_max_charging_current": 5.0,
        "battery_voltage": 200.0,
        "bdc_rated_power": 10600.0,
    }
    run = _run(full_unit, readings)
    assert run._battery_ceiling() == 1000

    run.capabilities = frozenset({Capability.BATTERY, Capability.SUNGROW_BATTERY})
    assert run._battery_ceiling() > 1000
