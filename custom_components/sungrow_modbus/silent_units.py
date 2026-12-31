"""The units behind an endpoint that did not answer, so they are asked once.

Setup looks for a battery pack, a wallbox and an EnergyBridge, and a unit that
is not there costs its timeout at every start and every reload. Behind a Modbus
proxy that is 20 s each, for every other reader of the proxy too: 101 s at a
house with none of them (`.wiki/wiki/concepts/contention.md`). So the entry
keeps which units stayed silent, and setup leaves them out.

Asked again: where a device the entry has had was not found on the units that
answer, the kept ones it may be at; everything, after *Look for new devices*,
at another address, or over another path. A unit that refused costs nothing and
is never kept.
"""

from __future__ import annotations

from typing import Any

from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from sungrow_modbus.sweep import ENERGYBRIDGE, PACK, WALLBOX, Found

from .const import CONF_MODE, CONF_SILENT_UNITS, CONF_UNIT_ID, DOMAIN, MODE_DEVICES
from .coordinator import (
    SungrowBatteryCoordinator,
    SungrowConfigEntry,
    SungrowEnergyBridgeCoordinator,
    SungrowWallboxCoordinator,
)

_ROUTE = "route"
_UNITS = "units"

#: The sweep's name for each kind of sub-device.
SWEEP_KIND: dict[str, str] = {
    SungrowBatteryCoordinator.kind: PACK,
    SungrowWallboxCoordinator.kind: WALLBOX,
    SungrowEnergyBridgeCoordinator.kind: ENERGYBRIDGE,
}


@callback
def known(hass: HomeAssistant, entry: SungrowConfigEntry, serial: str) -> set[str]:
    """Return the kinds of device this entry has had, by the device registry.

    Without one its owner disabled: it is not missed.
    """
    registry = dr.async_get(hass)
    return {
        kind
        for kind in SWEEP_KIND
        if (
            device := registry.async_get_device_by_identifier(
                (DOMAIN, f"{serial}-{kind}"), entry.entry_id
            )
        )
        is not None
        and device.disabled_by is None
    }


def _where(entry: SungrowConfigEntry) -> dict[str, Any]:
    return {key: entry.data.get(key) for key in (CONF_HOST, CONF_PORT, CONF_UNIT_ID)}


@callback
def skipped(entry: SungrowConfigEntry, route: str | None) -> frozenset[int]:
    """Return the units setup need not ask.

    None for a diagnostics-only entry, which has no button to look again. A
    path that could not be measured this time is no other path. The ones a
    missing device may be at are asked after all (`missed`).
    """
    kept = entry.data.get(CONF_SILENT_UNITS)
    if not kept or entry.data.get(CONF_MODE, MODE_DEVICES) != MODE_DEVICES:
        return frozenset()
    if any(kept.get(key) != value for key, value in _where(entry).items()):
        return frozenset()
    if route and kept.get(_ROUTE) and route != kept[_ROUTE]:
        return frozenset()
    return frozenset(kept.get(_UNITS, ()))


@callback
def missed(
    hass: HomeAssistant, entry: SungrowConfigEntry, serial: str, found: Found
) -> tuple[str, ...]:
    """Return the sweep's kinds this entry has had and a sweep did not find.

    Only these are worth a silent unit's timeout. Asked for every kind the
    entry has had, found or not, a house with a pack and a wallbox behind its
    dongle paid for each empty unit up to 4 at every start: 31 s rather than
    about 5 at one (#828).
    """
    return tuple(
        SWEEP_KIND[kind]
        for kind in sorted(known(hass, entry, serial))
        if found.unit_of(SWEEP_KIND[kind]) is None
    )


@callback
def async_keep(
    hass: HomeAssistant,
    entry: SungrowConfigEntry,
    units: frozenset[int],
    route: str | None,
) -> None:
    """Store the units that stayed silent or were left out, for the next setup."""
    kept = entry.data.get(CONF_SILENT_UNITS) or {}
    new = {
        **_where(entry),
        _ROUTE: route or kept.get(_ROUTE),
        _UNITS: sorted(units),
    }
    if new != kept:
        hass.config_entries.async_update_entry(
            entry, data={**entry.data, CONF_SILENT_UNITS: new}
        )


@callback
def async_forget(hass: HomeAssistant, entry: SungrowConfigEntry) -> None:
    """Have the next setup ask every unit again."""
    if CONF_SILENT_UNITS in entry.data:
        data = {k: v for k, v in entry.data.items() if k != CONF_SILENT_UNITS}
        hass.config_entries.async_update_entry(entry, data=data)
