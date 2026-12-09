"""The house behind a master/slave cluster, added up from its inverters.

Each inverter counts itself, and neither tells the house's story alone:

- **A master's load power leaves its slaves out.** It is the master's own AC
  output less the export, measured at two-inverter houses (wiki:
  installation-swo14, "the host's load power leaves the slave's output
  out"), so it reads low by what the slaves make and goes negative at noon.
  A slave has no meter and reports none.
- **The energy each inverter says the house consumed cannot be added up.**
  That figure is a balance clamped at zero (`Derived._consumed`), and a
  master exporting its slaves' production runs negative: its lifetime total
  reads 0. So the balance is made once, over every counter of the cluster.

What an inverter measures itself -- PV, AC output, battery -- is summed over
the members; the grid is the master's, whose meter it is.

**Never a partial sum.** One member not answering makes the value
unavailable, as `external.py` has it for a foreign inverter: a total missing
an inverter is a plausible wrong number.
"""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import device_registry as dr, entity_registry as er
from sungrow_modbus import Capability

from . import cluster
from .const import DOMAIN, PLACEMENT_BEHIND_METER
from .coordinator import SungrowConfigEntry, SungrowRuntimeData
from .external import external_power

#: Fields an inverter without a battery need not answer: it adds nothing.
BATTERY_FIELDS = frozenset(
    {
        "battery_power",
        "daily_battery_charge",
        "daily_battery_discharge",
        "total_battery_charge",
        "total_battery_discharge",
    }
)


def device_identifier(serial: str) -> tuple[str, str]:
    """Return what identifies the site device of the cluster this master leads."""
    return (DOMAIN, f"{serial}_site")


def device_info(master: SungrowConfigEntry) -> dr.DeviceInfo:
    """Return the site device: a service of the master's entry, no hardware."""
    assert master.unique_id is not None
    return dr.DeviceInfo(
        identifiers={device_identifier(master.unique_id)},
        translation_key="site",
        manufacturer="Sungrow",
        entry_type=dr.DeviceEntryType.SERVICE,
    )


@callback
def async_slave_loaded(hass: HomeAssistant, slave: SungrowConfigEntry) -> None:
    """Have its master's site add this inverter in now.

    At a restart the master may load first, and its energies would then stay
    unavailable until the slowest tier's next poll, ten minutes on.
    """
    for entry in cluster.hybrid_entries(hass).values():
        if slave.unique_id not in cluster.slaves_of(entry):
            continue
        runtime: SungrowRuntimeData | None = getattr(entry, "runtime_data", None)
        for coordinator in runtime.coordinators.values() if runtime else ():
            coordinator.async_update_listeners()


class NotReporting(Exception):
    """An inverter or a source the value needs is not answering."""


class Site:
    """Read the cluster whose master is this entry."""

    def __init__(self, hass: HomeAssistant, master: SungrowConfigEntry) -> None:
        """Hold the master's entry; the slaves are looked up on each reading."""
        self._hass = hass
        self._master = master

    @property
    def serials(self) -> tuple[str, ...]:
        """Return every member's serial, the master's first."""
        assert self._master.unique_id is not None
        return (self._master.unique_id, *cluster.slaves_of(self._master))

    @property
    def reporting(self) -> int:
        """Return how many of the members are set up and answering."""
        return sum(self._runtime(serial) is not None for serial in self.serials)

    @property
    def silent(self) -> list[str]:
        """Name the members that are not: by title, a serial never shown."""
        entries = cluster.hybrid_entries(self._hass)
        return [
            entries[serial].title if serial in entries else "?"
            for serial in self.serials
            if self._runtime(serial) is None
        ]

    def _runtime(self, serial: str) -> SungrowRuntimeData | None:
        entry = cluster.hybrid_entries(self._hass).get(serial)
        # In progress counts: the sensors are added, and a slave announces
        # itself (`async_slave_loaded`), before the entry's state says loaded.
        if entry is None or entry.state not in (
            ConfigEntryState.LOADED,
            ConfigEntryState.SETUP_IN_PROGRESS,
        ):
            return None
        runtime: SungrowRuntimeData | None = getattr(entry, "runtime_data", None)
        if runtime is None:
            return None
        answering = any(c.last_update_success for c in runtime.coordinators.values())
        return runtime if answering else None

    def _read(self, serial: str, field: str) -> float:
        runtime = self._runtime(serial)
        if runtime is None:
            raise NotReporting(field)
        if field in BATTERY_FIELDS and Capability.BATTERY not in runtime.capabilities:
            return 0.0
        component = runtime.component_of(field)
        coordinator = runtime.coordinators.get(component)
        if (
            coordinator is None
            or not coordinator.last_update_success
            or not coordinator.answering(component)
        ):
            raise NotReporting(field)
        value = coordinator.device.field(field)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise NotReporting(field)
        return float(value)

    def total(self, field: str) -> float:
        """Return a field summed over every member."""
        return sum(self._read(serial, field) for serial in self.serials)

    def master(self, field: str) -> float:
        """Return the master's own reading."""
        return self._read(self.serials[0], field)

    def slaves(self, field: str) -> float:
        """Return a field summed over the slaves."""
        return sum(self._read(serial, field) for serial in self.serials[1:])

    def foreign(self, *, behind_meter_only: bool) -> float:
        """Return what the master's owner named as other generation, in watts.

        A cluster member named there is left out: it is in the sums already.
        """
        runtime: SungrowRuntimeData = self._master.runtime_data
        if behind_meter_only and runtime.external_placement != PLACEMENT_BEHIND_METER:
            return 0.0
        entries = cluster.hybrid_entries(self._hass)
        own = {entries[s].entry_id for s in self.serials if s in entries}
        registry = er.async_get(self._hass)
        sources = [
            source
            for source in runtime.external_sources
            if (entry := registry.async_get(source)) is None
            or entry.config_entry_id not in own
        ]
        watts, _missing = external_power(self._hass, sources)
        if watts is None:
            raise NotReporting("external_sources")
        return watts


# -- the values ---------------------------------------------------------------


def pv_power(site: Site) -> float:
    """PV input of every inverter, and another make's output beside it."""
    return site.total("total_dc_power") + site.foreign(behind_meter_only=False)


def ac_output_power(site: Site) -> float:
    """AC output of every inverter."""
    return site.total("total_active_power")


def load_power(site: Site) -> float:
    """Return what the house draws: the master's figure and what it leaves out.

    Not clamped, as `external.combined` is not: negative for longer than a
    poll says a generator is missing from the cluster.
    """
    return (
        site.master("load_power")
        + site.slaves("total_active_power")
        + site.foreign(behind_meter_only=True)
    )


def battery_power(site: Site) -> float:
    """Battery power of every inverter, positive while discharging."""
    return site.total("battery_power")


def daily_pv_generation(site: Site) -> float:
    """PV energy of every inverter today."""
    return site.total("daily_pv_generation")


def total_pv_generation(site: Site) -> float:
    """PV energy of every inverter since it was installed."""
    return site.total("total_pv_generation")


def _consumed(site: Site, period: str) -> float:
    """Return the cluster's energy balance, clamped as `Derived._consumed` is."""
    return max(
        site.total(f"{period}_pv_generation")
        + site.total(f"{period}_battery_discharge")
        - site.total(f"{period}_battery_charge")
        + site.master(f"{period}_imported_energy")
        - site.master(f"{period}_exported_energy"),
        0.0,
    )


def daily_consumed_energy(site: Site) -> float:
    """Return what the house used today."""
    return _consumed(site, "daily")


def total_consumed_energy(site: Site) -> float:
    """Return what the house has used since the cluster was installed."""
    return _consumed(site, "total")


def self_consumption_today(site: Site) -> float | None:
    """Percent of today's PV energy that did not leave the house.

    None before the day's first generation: a share of nothing.
    """
    generated = site.total("daily_pv_generation")
    exported = site.master("daily_exported_energy")
    if generated <= 0:
        return None
    return min(max(100 * (1 - exported / generated), 0.0), 100.0)
