"""The sensors of a Site entry: a master and its slaves added up.

No legacy ids: the YAML package
had one set of entities per inverter and no sum. `site.py` has the
arithmetic and why it is not simply each inverter's own figure added up.

The daily energies have no state class. Two inverters reset at midnight by
their own clocks, so the sum falls in steps, and `total_increasing` would
take the remainder of the first step for new energy. The totals carry the
statistics.

From github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant (MIT).
Keep this line with any copy -- `doc/attribution.md`.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.sensor import SensorDeviceClass, SensorStateClass
from homeassistant.const import PERCENTAGE, EntityCategory, UnitOfEnergy, UnitOfPower
from sungrow_modbus import Capability

from . import site
from .entity import SungrowSensorDescription


@dataclass(frozen=True, kw_only=True)
class SungrowSiteSensorDescription(SungrowSensorDescription):
    """Describe a value of the whole cluster.

    `depends_on` names the master's fields among what it reads: the sensor
    is written when the master has read them, and cannot exist without.
    """

    value: Callable[[site.Site], float | None]
    component: str = "site"
    field: str = ""


def _power(
    key: str,
    value: Callable[[site.Site], float | None],
    *depends_on: str,
    requires: Capability | None = None,
) -> SungrowSiteSensorDescription:
    return SungrowSiteSensorDescription(
        key=key,
        translation_key=key,
        value=value,
        depends_on=depends_on,
        requires=requires,
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
    )


def _energy(
    key: str,
    value: Callable[[site.Site], float | None],
    *depends_on: str,
) -> SungrowSiteSensorDescription:
    """Return a Site energy: a sum over its members, with no state class.

    No long-term statistics, the lifetime totals included: the value is a sum
    over whoever the Site names now, so an inverter added, removed or swapped
    steps it by a whole lifetime counter, and Home Assistant books every step
    of a total as energy (and a moved `last_reset` as a counter begun again
    at 0, which books the whole value). The members' own counters carry the
    statistics; the Energy dashboard adds several sources itself.
    """
    return SungrowSiteSensorDescription(
        key=key,
        translation_key=key,
        value=value,
        depends_on=depends_on,
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        suggested_display_precision=1,
    )


#: The sensor that counts the inverters answering, and names the silent ones.
SITE_COUNT = "site_inverters_counted"

SITE_SENSORS: tuple[SungrowSiteSensorDescription, ...] = (
    _power("site_pv_power", site.pv_power, "total_dc_power"),
    _power("site_load_power", site.load_power, "load_power"),
    _power("site_ac_output_power", site.ac_output_power, "total_active_power"),
    _power(
        "site_battery_power",
        site.battery_power,
        "battery_power",
        requires=Capability.BATTERY,
    ),
    _energy(
        "site_daily_pv_generation", site.daily_pv_generation, "daily_pv_generation"
    ),
    _energy(
        "site_total_pv_generation",
        site.total_pv_generation,
        "total_pv_generation",
    ),
    _energy(
        "site_daily_consumed_energy",
        site.daily_consumed_energy,
        "daily_pv_generation",
        "daily_imported_energy",
        "daily_exported_energy",
    ),
    _energy(
        "site_total_consumed_energy",
        site.total_consumed_energy,
        "total_pv_generation",
        "total_imported_energy",
        "total_exported_energy",
    ),
    SungrowSiteSensorDescription(
        key="site_self_consumption_of_today",
        translation_key="site_self_consumption_of_today",
        value=site.self_consumption_today,
        depends_on=("daily_pv_generation", "daily_exported_energy"),
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
    ),
    SungrowSiteSensorDescription(
        key=SITE_COUNT,
        translation_key=SITE_COUNT,
        value=lambda cluster: cluster.reporting,
        depends_on=("total_dc_power",),
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
)
