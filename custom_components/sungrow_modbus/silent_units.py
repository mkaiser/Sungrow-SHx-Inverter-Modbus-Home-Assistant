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
    MOST_PACKS,
    SungrowBatteryCoordinator,
    SungrowConfigEntry,
    SungrowEnergyBridgeCoordinator,
    SungrowWallboxCoordinator,
    further_pack_kind,
)

_ROUTE = "route"
_UNITS = "units"

#: Each battery stack's kind, in the order of the row: `battery`, `battery_2`.
PACK_KINDS: tuple[str, ...] = (
    SungrowBatteryCoordinator.kind,
    *(further_pack_kind(number) for number in range(2, MOST_PACKS + 1)),
)

#: The sweep's name for each kind of sub-device.
SWEEP_KIND: dict[str, str] = {
    **dict.fromkeys(PACK_KINDS, PACK),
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


def unit_of(found: Found, kind: str) -> int | None:
    """Return where a sweep found this kind: a stack by its place in the row."""
    if kind in PACK_KINDS:
        place = PACK_KINDS.index(kind)
        return found.packs[place] if place < len(found.packs) else None
    return found.unit_of(SWEEP_KIND[kind])


def in_order(found: Found, had: set[str]) -> Found:
    """Trust a stack's place in the row only where no unit before it was silent.

    For an entry that has had several. With one there is none to confuse it
    with, and behind a dongle it may sit past a unit that stays silent.
    """
    return found.without_gap() if had.intersection(PACK_KINDS[1:]) else found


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
        dict.fromkeys(
            SWEEP_KIND[kind]
            for kind in sorted(known(hass, entry, serial))
            if unit_of(found, kind) is None
        )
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
