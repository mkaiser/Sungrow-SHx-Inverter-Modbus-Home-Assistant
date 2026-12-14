"""Entity descriptions for a Sungrow EnergyBridge, hand-written.

Mapped from the bridge's point table (`sungrow_modbus.energybridge.registers`)
and read only: the table has nothing to write. No legacy id to preserve, as
the YAML package never covered the bridge.

Channel 2 is a second CT, named by channel because what it carries is the
site's choice; its entities are `CHANNEL_2_DESCRIPTIONS`, made only where a
counter of its own had moved at setup (`SungrowRuntimeData.
energybridge_channel_2`). The counters reset when the bridge is energised, so
they are `total_increasing`: a drop is a reset, never a negative reading.

From github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant (MIT),
where `doc/architecture.md` records which document or measurement each
register comes from. Keep this line with any copy -- `doc/attribution.md`.
"""

from __future__ import annotations

from homeassistant.components.sensor import SensorDeviceClass, SensorStateClass
from homeassistant.const import (
    EntityCategory,
    UnitOfElectricCurrent,
    UnitOfElectricPotential,
    UnitOfEnergy,
    UnitOfFrequency,
    UnitOfPower,
    UnitOfReactivePower,
)
from sungrow_modbus.energybridge.registers import SWITCH_STATUS

from .entity import SungrowSensorDescription, states_of


def _power(channel: int) -> SungrowSensorDescription:
    return SungrowSensorDescription(
        key=f"energybridge_channel_{channel}_power",
        component="energybridge_live",
        field=f"channel_{channel}_power",
        translation_key=f"energybridge_channel_{channel}_power",
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
    )


def _current(channel: int) -> SungrowSensorDescription:
    return SungrowSensorDescription(
        key=f"energybridge_channel_{channel}_current",
        component="energybridge_live",
        field=f"channel_{channel}_current",
        translation_key=f"energybridge_channel_{channel}_current",
        device_class=SensorDeviceClass.CURRENT,
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
    )


def _reactive(channel: int) -> SungrowSensorDescription:
    # Read with the counters, every 30th firing, rather than in a request of
    # its own on the link the inverter shares: a diagnostic, for the power
    # factor, not a live reading.
    return SungrowSensorDescription(
        key=f"energybridge_channel_{channel}_reactive_power",
        component="energybridge_counters",
        field=f"channel_{channel}_reactive_power",
        translation_key=f"energybridge_channel_{channel}_reactive_power",
        device_class=SensorDeviceClass.REACTIVE_POWER,
        native_unit_of_measurement=UnitOfReactivePower.VOLT_AMPERE_REACTIVE,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
    )


def _energy(channel: int, direction: str) -> SungrowSensorDescription:
    return SungrowSensorDescription(
        key=f"energybridge_channel_{channel}_{direction}_energy",
        component="energybridge_counters",
        field=f"channel_{channel}_{direction}_energy",
        translation_key=f"energybridge_channel_{channel}_{direction}_energy",
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        suggested_display_precision=2,
    )


#: What every bridge has: the switch, the grid port and its counters.
ENERGYBRIDGE_DESCRIPTIONS: tuple[SungrowSensorDescription, ...] = (
    SungrowSensorDescription(
        key="energybridge_switch_status",
        component="energybridge_live",
        field="switch_status",
        translation_key="energybridge_switch_status",
        device_class=SensorDeviceClass.ENUM,
        options=list(states_of(SWITCH_STATUS)),
        states=states_of(SWITCH_STATUS),
    ),
    SungrowSensorDescription(
        key="energybridge_channel_1_voltage",
        component="energybridge_live",
        field="channel_1_voltage",
        translation_key="energybridge_channel_1_voltage",
        device_class=SensorDeviceClass.VOLTAGE,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
    ),
    SungrowSensorDescription(
        key="energybridge_frequency",
        component="energybridge_live",
        field="frequency",
        translation_key="energybridge_frequency",
        device_class=SensorDeviceClass.FREQUENCY,
        native_unit_of_measurement=UnitOfFrequency.HERTZ,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
    ),
    _power(1),
    _current(1),
    _reactive(1),
    _energy(1, "forward"),
    _energy(1, "reverse"),
    SungrowSensorDescription(
        key="energybridge_breaker_trips",
        component="energybridge_counters",
        field="breaker_trips",
        translation_key="energybridge_breaker_trips",
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    SungrowSensorDescription(
        key="energybridge_firmware_version",
        component="energybridge_identity",
        field="firmware_version",
        translation_key="energybridge_firmware_version",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
)

#: The second CT's, where it carries something.
CHANNEL_2_DESCRIPTIONS: tuple[SungrowSensorDescription, ...] = (
    _power(2),
    _current(2),
    _reactive(2),
    _energy(2, "forward"),
    _energy(2, "reverse"),
)
