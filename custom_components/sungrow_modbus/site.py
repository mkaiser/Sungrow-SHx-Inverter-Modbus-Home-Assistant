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
the members; the grid is the master's, whose meter it is. An inverter that is
no member but makes power here, of another make or a Sungrow that is neither
master nor slave, is added from the sensors its owner named on the Site.

**Never a partial sum.** One member not answering makes the value
unavailable, as `external.py` has it for a foreign inverter: a total missing
an inverter is a plausible wrong number.

The Site is a config entry of its own (`cluster.py`) and polls nothing: its
sensors are written when the master has read, so they appear and come back
with the inverters, in whatever order the entries load.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable

from homeassistant.config_entries import (
    SIGNAL_CONFIG_ENTRY_CHANGED,
    ConfigEntry,
    ConfigEntryChange,
    ConfigEntryState,
)
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from sungrow_modbus import Capability

from . import cluster
from .const import (
    CLUSTER_MASTER,
    CLUSTER_SLAVES,
    CONF_CLUSTER,
    DOMAIN,
    OTHER_DAILY_ENERGY,
    OTHER_OWN_METER,
    OTHER_POWER,
    OTHER_TOTAL_ENERGY,
)
from .coordinator import SungrowRuntimeData
from .external import external_energy, external_power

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


#: What the record of an inverter outside the cluster may name a sensor for.
FOREIGN = (OTHER_POWER, OTHER_DAILY_ENERGY, OTHER_TOTAL_ENERGY)


class NotReporting(Exception):
    """An inverter or a source the value needs is not answering."""


class Site:
    """Read the cluster a Site entry names."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Take the members' serials; the inverters are looked up on each reading."""
        answer = entry.options[CONF_CLUSTER]
        self._hass = hass
        self._entry = entry
        #: Every member's serial, the master's first.
        self.serials: tuple[str, ...] = (
            answer[CLUSTER_MASTER],
            *answer[CLUSTER_SLAVES],
        )

    @property
    def entry_id(self) -> str:
        """Return the Site entry's id, which its sensors' unique ids start with."""
        return self._entry.entry_id

    @property
    def device_info(self) -> dr.DeviceInfo:
        """Return the Site's device: a service, no hardware."""
        return dr.DeviceInfo(
            identifiers={cluster.site_identifier(self._entry)},
            translation_key="site",
            manufacturer="Sungrow",
            entry_type=dr.DeviceEntryType.SERVICE,
        )

    @callback
    def async_on_member_change(self, act: CALLBACK_TYPE) -> CALLBACK_TYPE:
        """Call back when a member's entry loads, unloads, comes or goes."""

        @callback
        def _changed(_change: ConfigEntryChange, entry: ConfigEntry) -> None:
            if entry.domain == DOMAIN and entry.unique_id in self.serials:
                act()

        return async_dispatcher_connect(
            self._hass, SIGNAL_CONFIG_ENTRY_CHANGED, _changed
        )

    def can_have(self, fields: Iterable[str], requires: Capability | None) -> bool:
        """Whether a sensor of these fields can exist yet.

        Asked again whenever a member changes: which groups the master polls,
        and whether anyone has a battery, is known once they have loaded.
        """
        runtime = self._loaded(self.serials[0])
        if runtime is None or self._polled(runtime, fields) is None:
            return False
        return requires is None or any(
            requires in member.capabilities
            for serial in self.serials
            if (member := self._loaded(serial)) is not None
        )

    @callback
    def async_listen(
        self, fields: Iterable[str], act: Callable[[], None]
    ) -> CALLBACK_TYPE | None:
        """Call back on the master's poll of these fields, or None while it is down."""
        runtime = self._loaded(self.serials[0])
        if runtime is None or (component := self._polled(runtime, fields)) is None:
            return None
        return runtime.coordinator_for(component).async_add_listener(act)

    @staticmethod
    def _polled(runtime: SungrowRuntimeData, fields: Iterable[str]) -> str | None:
        """Return the component polled most often of these, None if one is not.

        A master with no battery polls no battery power; its PV is on the
        same group and stands in.
        """
        named = tuple(
            "total_dc_power"
            if field in BATTERY_FIELDS
            and Capability.BATTERY not in runtime.capabilities
            else field
            for field in fields
        )
        if any(runtime.component_of(one) not in runtime.coordinators for one in named):
            return None
        return runtime.fastest_component(named)

    @property
    def reporting(self) -> int:
        """Return how many of the members are set up and answering."""
        return sum(self._runtime(serial) is not None for serial in self.serials)

    @property
    def silent(self) -> list[str]:
        """Name the members that are not, and the other generation's sensors.

        A member by its title, a serial never shown; a sensor by its id.
        """
        entries = cluster.hybrid_entries(self._hass)
        return [
            *(
                entries[serial].title if serial in entries else "?"
                for serial in self.serials
                if self._runtime(serial) is None
            ),
            *(source for named in FOREIGN for source in self._foreign(named)[1]),
        ]

    def _loaded(self, serial: str) -> SungrowRuntimeData | None:
        """Return a member's runtime data, None while its entry is not loaded."""
        entry = cluster.hybrid_entries(self._hass).get(serial)
        if entry is None or entry.state is not ConfigEntryState.LOADED:
            return None
        runtime: SungrowRuntimeData | None = getattr(entry, "runtime_data", None)
        return runtime

    def _runtime(self, serial: str) -> SungrowRuntimeData | None:
        """Return the runtime data of a member that answers, else None."""
        if (runtime := self._loaded(serial)) is None:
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

    def foreign(self, quantity: str, *, behind_meter_only: bool) -> float:
        """Return what the inverters outside the cluster say, in W or kWh.

        `quantity` is the field of their records that names the sensor. One
        with no sensor for it is left out: its owner was told so.
        """
        value, _missing = self._foreign(quantity, behind_meter_only)
        if value is None:
            raise NotReporting(quantity)
        return value

    def _foreign(
        self, quantity: str, behind_meter_only: bool = False
    ) -> tuple[float | None, tuple[str, ...]]:
        """Return the sum of one quantity, and which sensors did not answer."""
        sources = [
            one[quantity]
            for one in cluster.others(self._hass, self._entry)
            if one.get(quantity)
            and not (behind_meter_only and one.get(OTHER_OWN_METER))
        ]
        add_up = external_power if quantity == OTHER_POWER else external_energy
        return add_up(self._hass, sources)


# -- the values ---------------------------------------------------------------


def pv_power(site: Site) -> float:
    """PV input of every inverter, and the output of one outside the cluster."""
    return site.total("total_dc_power") + site.foreign(
        OTHER_POWER, behind_meter_only=False
    )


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
        + site.foreign(OTHER_POWER, behind_meter_only=True)
    )


def battery_power(site: Site) -> float:
    """Battery power of every inverter, positive while discharging."""
    return site.total("battery_power")


def daily_pv_generation(site: Site) -> float:
    """PV energy of every inverter today."""
    return site.total("daily_pv_generation") + site.foreign(
        OTHER_DAILY_ENERGY, behind_meter_only=False
    )


def total_pv_generation(site: Site) -> float:
    """PV energy of every inverter since it was installed."""
    return site.total("total_pv_generation") + site.foreign(
        OTHER_TOTAL_ENERGY, behind_meter_only=False
    )


def _consumed(site: Site, period: str, foreign: str) -> float:
    """Return the cluster's energy balance, clamped as `Derived._consumed` is."""
    return max(
        site.total(f"{period}_pv_generation")
        + site.foreign(foreign, behind_meter_only=True)
        + site.total(f"{period}_battery_discharge")
        - site.total(f"{period}_battery_charge")
        + site.master(f"{period}_imported_energy")
        - site.master(f"{period}_exported_energy"),
        0.0,
    )


def daily_consumed_energy(site: Site) -> float:
    """Return what the house used today."""
    return _consumed(site, "daily", OTHER_DAILY_ENERGY)


def total_consumed_energy(site: Site) -> float:
    """Return what the house has used since the cluster was installed."""
    return _consumed(site, "total", OTHER_TOTAL_ENERGY)


def self_consumption_today(site: Site) -> float | None:
    """Percent of today's PV energy that did not leave the house.

    None before the day's first generation: a share of nothing.
    """
    generated = site.total("daily_pv_generation") + site.foreign(
        OTHER_DAILY_ENERGY, behind_meter_only=True
    )
    exported = site.master("daily_exported_energy")
    if generated <= 0:
        return None
    return min(max(100 * (1 - exported / generated), 0.0), 100.0)
