"""The trackers an inverter has shown carrying a string, kept across setups.

At night a third tracker reads 0 V and 0 A, which is also what a WiNet-S
answers for a tracker that is not there, so the probe reads it as absent
(`capabilities.ZERO_MEANS_ABSENT`). An entry set up after dark, by a restart or
an update, then lost its MPPT3 entities until the first daylight poll reloaded
it (#831). So the entry keeps each tracker the probe has once granted
(`capabilities.KEPT_ONCE_SEEN`), and the next setup reads a night's zeros as a
night. The sentinel still reads as absence, so a kept tracker on a device that
says it has none is not made.
"""

from __future__ import annotations

from homeassistant.core import HomeAssistant, callback
from sungrow_modbus import Capability
from sungrow_modbus.hybrid_inverter.capabilities import KEPT_ONCE_SEEN

from .const import CONF_SEEN_TRACKERS
from .coordinator import SungrowConfigEntry


@callback
def kept(entry: SungrowConfigEntry) -> frozenset[Capability]:
    """Return the trackers this entry has seen carrying a string."""
    names = entry.data.get(CONF_SEEN_TRACKERS) or ()
    return frozenset(
        capability for capability in KEPT_ONCE_SEEN if capability.value in names
    )


@callback
def async_keep(
    hass: HomeAssistant, entry: SungrowConfigEntry, capabilities: frozenset[Capability]
) -> None:
    """Add the trackers setup found to those kept; never drop one."""
    seen = kept(entry) | (capabilities & KEPT_ONCE_SEEN)
    if seen == kept(entry):
        return
    hass.config_entries.async_update_entry(
        entry,
        data={**entry.data, CONF_SEEN_TRACKERS: sorted(c.value for c in seen)},
    )
