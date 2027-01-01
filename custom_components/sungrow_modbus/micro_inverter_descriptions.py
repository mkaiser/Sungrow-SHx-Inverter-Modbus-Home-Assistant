"""Entity descriptions for a Sungrow microinverter, hand-written.

The YAML package never read one, so there is **no legacy id to preserve**.
Every key starts `micro_`, so no translation key meets another device's.
`tests/test_micro_inverter_entities.py` is their guard: every `field` resolves
on `SungrowMicroInverter`, and none is a `_raw` code.

**A PV input gets its entities by the model** (`SungrowMicroInverter.serves`):
one on an S450S, two on an S800S and S1000S, four on an S1600S.

**What the map leaves out, and why**, is in
`sungrow_modbus.micro_inverter.registers`. Nothing is writable: nobody has
written a microinverter over Modbus yet.

From github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant (MIT),
where `doc/architecture.md` records which document or measurement each
register comes from. Keep this line with any copy -- `doc/attribution.md`.
"""

from __future__ import annotations

from homeassistant.components.sensor import SensorDeviceClass, SensorStateClass
from homeassistant.const import (
    EntityCategory,
    UnitOfApparentPower,
    UnitOfElectricCurrent,
    UnitOfElectricPotential,
    UnitOfEnergy,
    UnitOfFrequency,
    UnitOfPower,
    UnitOfTemperature,
)
from sungrow_modbus.micro_inverter.registers import OPERATING_STATE, POWER_LIMITATION

from .entity import SungrowSensorDescription, states_of

#: The prefix every key carries.
PREFIX = "micro_"

_W = UnitOfPower.WATT
_V = UnitOfElectricPotential.VOLT
_A = UnitOfElectricCurrent.AMPERE
_KWH = UnitOfEnergy.KILO_WATT_HOUR
_DIAGNOSTIC = EntityCategory.DIAGNOSTIC


def _sensor(
    component: str,
    field: str,
    device_class: SensorDeviceClass | None = None,
    unit: str | None = None,
    state_class: SensorStateClass | None = SensorStateClass.MEASUREMENT,
    *,
    precision: int | None = None,
    category: EntityCategory | None = None,
) -> SungrowSensorDescription:
    """Describe one value read off the microinverter."""
    key = f"{PREFIX}{field}"
    return SungrowSensorDescription(
        key=key,
        component=component,
        field=field,
        translation_key=key,
        device_class=device_class,
        native_unit_of_measurement=unit,
        state_class=state_class,
        suggested_display_precision=precision,
        entity_category=category,
    )


def _enum(
    component: str, field: str, table: dict[int, str]
) -> SungrowSensorDescription:
    """Describe a coded value, its states the table's."""
    key = f"{PREFIX}{field}"
    return SungrowSensorDescription(
        key=key,
        component=component,
        field=field,
        translation_key=key,
        device_class=SensorDeviceClass.ENUM,
        options=list(states_of(table)),
        states=states_of(table),
    )


def _input(number: int) -> tuple[SungrowSensorDescription, ...]:
    """Describe one PV input."""
    name = f"mppt{number}"
    return (
        _sensor("input_power", f"{name}_power", SensorDeviceClass.POWER, _W),
        _sensor(
            "inputs", f"{name}_voltage", SensorDeviceClass.VOLTAGE, _V, precision=1
        ),
        _sensor(
            "inputs", f"{name}_current", SensorDeviceClass.CURRENT, _A, precision=1
        ),
        _sensor(
            "input_yield",
            f"{name}_yield",
            SensorDeviceClass.ENERGY,
            _KWH,
            SensorStateClass.TOTAL_INCREASING,
            precision=2,
        ),
    )


MICRO_INVERTER_DESCRIPTIONS: tuple[SungrowSensorDescription, ...] = (
    _enum("output", "operating_state", OPERATING_STATE),
    _sensor("output", "active_power", SensorDeviceClass.POWER, _W),
    _sensor("output", "total_dc_power", SensorDeviceClass.POWER, _W),
    _sensor(
        "total",
        "total_yield",
        SensorDeviceClass.ENERGY,
        _KWH,
        SensorStateClass.TOTAL_INCREASING,
        precision=1,
    ),
    _sensor(
        "output",
        "apparent_power",
        SensorDeviceClass.APPARENT_POWER,
        UnitOfApparentPower.VOLT_AMPERE,
    ),
    _sensor("output", "power_factor", SensorDeviceClass.POWER_FACTOR, precision=2),
    _sensor("output", "grid_voltage", SensorDeviceClass.VOLTAGE, _V, precision=1),
    _sensor("output", "grid_current", SensorDeviceClass.CURRENT, _A, precision=1),
    _sensor(
        "output",
        "grid_frequency",
        SensorDeviceClass.FREQUENCY,
        UnitOfFrequency.HERTZ,
        precision=2,
    ),
    _sensor(
        "output",
        "device_temperature",
        SensorDeviceClass.TEMPERATURE,
        UnitOfTemperature.CELSIUS,
        precision=1,
    ),
    *(description for number in range(1, 5) for description in _input(number)),
    _enum("power_limit", "power_limitation", POWER_LIMITATION),
    _sensor(
        "power_limit", "power_limit", SensorDeviceClass.POWER, _W, state_class=None
    ),
    _sensor(
        "rating",
        "rated_active_power",
        SensorDeviceClass.POWER,
        UnitOfPower.KILO_WATT,
        state_class=None,
        precision=2,
        category=_DIAGNOSTIC,
    ),
)
