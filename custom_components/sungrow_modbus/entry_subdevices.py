"""The devices behind a hybrid's endpoint: a pack, a wallbox, an EnergyBridge.

Each is looked for at setup, and none of them fails the inverter's entry.
"""

from __future__ import annotations

from datetime import timedelta
import logging

from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers import device_registry as dr, entity_registry as er
from sungrow_modbus import DEFAULT_INTERVALS, SungrowInverter
from sungrow_modbus.battery.device import SungrowBattery
from sungrow_modbus.energybridge import SungrowEnergyBridge
from sungrow_modbus.prober import Prober
from sungrow_modbus.sweep import KIND_UNITS, Found, async_sweep
from sungrow_modbus.wallbox.device import SungrowWallbox

from .battery_descriptions import MODULE_DESCRIPTIONS
from .const import CONF_KIND, CONF_WALLBOX_MANAGED_BY, DOMAIN, KIND_WALLBOX
from .coordinator import (
    MOST_PACKS,
    SungrowBatteryCoordinator,
    SungrowConfigEntry,
    SungrowEnergyBridgeCoordinator,
    SungrowWallboxCoordinator,
)
from .entry_setup import polled, unit_factory
from .route import ROUTE_MODULE, ROUTE_WINET
from .silent_units import in_order, known, missed

_LOGGER = logging.getLogger(__name__)


async def async_find(
    hass: HomeAssistant,
    entry: SungrowConfigEntry,
    prober: Prober,
    route: str | None,
    serial: str,
) -> Found:
    """Sweep the units behind this endpoint for a pack, a wallbox and a bridge.

    Which unit each answers on is **not** a setting and is never asked: it
    moves with the transport and with what else the dongle forwards
    (`sungrow_modbus.sweep`). Logged whole, because an owner whose device is
    not found wants to see which units were asked and what each said (#839).

    Units that were silent before are left out, and asked only for a device
    the entry has had that the others did not have (`silent_units.missed`).
    """
    module = route in (ROUTE_WINET, ROUTE_MODULE)
    had = known(hass, entry, serial)
    found = in_order(await async_sweep(prober, module), had)
    if (kinds := missed(hass, entry, serial, found)) and prober.ask_skipped(
        frozenset(unit for kind in kinds for unit in KIND_UNITS[kind])
    ):
        found = found.with_more(await async_sweep(prober, module, kinds))
        found = in_order(found, had)
    _LOGGER.debug("%s: units behind the endpoint: %s", entry.title, found.describe())
    return found


async def async_batteries(
    hass: HomeAssistant,
    entry: SungrowConfigEntry,
    inverter: SungrowInverter,
    intervals: dict[str, int],
    units: tuple[int, ...],
) -> tuple[SungrowBatteryCoordinator | None, tuple[SungrowBatteryCoordinator, ...]]:
    """Start polling each stack the sweep found: the first, and the ones after it.

    Parallel SBR or SBH stacks each answer on a unit of their own with the
    same map, read at bigz2012's two SBR224
    (`.wiki/wiki/entities/device-sbr-battery.md`).
    """
    if not units:
        _LOGGER.debug("%s: no Sungrow battery pack on this endpoint", entry.title)
        return None, ()
    first, *further = [
        await _async_battery(hass, entry, inverter, intervals, unit, number)
        for number, unit in enumerate(units[:MOST_PACKS], start=1)
    ]
    return first, tuple(pack for pack in further if pack is not None)


async def _async_battery(
    hass: HomeAssistant,
    entry: SungrowConfigEntry,
    inverter: SungrowInverter,
    intervals: dict[str, int],
    pack_unit: int,
    number: int,
) -> SungrowBatteryCoordinator | None:
    """Start polling one Sungrow pack the sweep found, or not.

    Finding none is the common case and not a failure. Most installations
    have no Sungrow pack. Either way the inverter's own battery entities are
    unaffected: they read the inverter's view of the pack, which is a
    different set of registers on a different unit.
    """
    battery = polled(SungrowBattery(unit_factory(hass, entry)(pack_unit), pack_unit))
    coordinator = SungrowBatteryCoordinator(
        hass,
        entry,
        battery,
        inverter,
        timedelta(seconds=intervals.get("medium", DEFAULT_INTERVALS["medium"])),
        number,
    )
    # The first read takes the module block too, to count the modules; the
    # poll keeps it while one of their entities is enabled or yet to be made.
    battery.poll_modules = True
    try:
        await coordinator.async_config_entry_first_refresh()
    except ConfigEntryNotReady:
        # The pack answered its probe and then did not answer a full read.
        # That is a reason to skip the pack, not to fail an entry whose
        # inverter is polling fine -- so this is caught rather than raised.
        _LOGGER.debug(
            "%s: a battery answered at unit %s but its first read failed",
            entry.title,
            pack_unit,
        )
        return None

    _LOGGER.debug(
        "%s: battery pack on unit %s, cell data %s",
        entry.title,
        pack_unit,
        "present" if battery.has_cell_data else "absent on this path",
    )
    coordinator.created_cells = battery.has_cell_data
    coordinator.created_modules = modules = battery.modules.fitted_modules
    # A module block that did not answer is asked again by the poll until it
    # does (`settle_modules`), and a pack that turns out to have more reloads
    # the entry (`SungrowSubDeviceCoordinator._async_recheck`).
    coordinator.poll_modules_wanted = _module_entity_enabled(hass, coordinator, modules)
    battery.poll_modules = coordinator.modules_unread or coordinator.poll_modules_wanted
    return coordinator


def _module_entity_enabled(
    hass: HomeAssistant,
    coordinator: SungrowBatteryCoordinator,
    modules: tuple[int, ...],
) -> bool:
    """Whether any of these modules' entities is enabled, or not made yet.

    Asked at setup only, which is enough: enabling an entity reloads the
    entry. One not in the registry yet is about to be created, enabled by
    default, so it counts; only an owner who disabled every one of them
    leaves the block unpolled.
    """
    registry = er.async_get(hass)
    for module in modules:
        for description in MODULE_DESCRIPTIONS[module]:
            entity_id = registry.async_get_entity_id(
                "sensor", DOMAIN, coordinator.entity_unique_id(description.key)
            )
            entity = registry.async_get(entity_id) if entity_id else None
            if entity is None or entity.disabled_by is None:
                return True
    return False


async def async_wallbox(
    hass: HomeAssistant,
    entry: SungrowConfigEntry,
    inverter: SungrowInverter,
    intervals: dict[str, int],
    wallbox_unit: int | None,
) -> tuple[SungrowWallboxCoordinator | None, str | None]:
    """Poll the wallbox the sweep found behind this inverter's dongle, or not.

    Usually unit 3 behind a WiNet-S, asked of the endpoint this entry already has.
    A wallbox never answers through the inverter's own LAN port. One with an
    address of its own is not read from here at all: the search offers it as
    an entry of its own (`async_setup_wallbox`), over TLS on port 516, and
    that is the path this integration prefers. Where such an entry exists for
    the same wallbox (its own serial), this entry leaves it out and removes
    the sub-device an earlier setup made, so one wallbox is one device.

    Returns the coordinator, or None; and the serial of a wallbox left to its
    own entry, so that entry's removal can hand it back.

    Finding nothing is the common case and never fails the entry. Where
    nothing answers here but a wallbox entry names this inverter as the one
    that manages it (`CONF_WALLBOX_MANAGED_BY`, the owner's answer), that
    wallbox is left to its entry just as one found behind the dongle is: an
    inverter on its LAN cable never sees the wallbox on its bus.
    """
    paired = _wallbox_managed_by(hass, entry)
    unit_for = unit_factory(hass, entry)
    if wallbox_unit is None:
        _LOGGER.debug("%s: no Sungrow wallbox on this endpoint", entry.title)
        return None, paired

    device = polled(SungrowWallbox(unit_for(wallbox_unit), wallbox_unit))
    coordinator = SungrowWallboxCoordinator(
        hass,
        entry,
        device,
        inverter,
        timedelta(seconds=intervals.get("fast", DEFAULT_INTERVALS["fast"])),
    )
    try:
        await coordinator.async_config_entry_first_refresh()
    except ConfigEntryNotReady:
        # Answered its probe and then failed a full read. A reason to skip the
        # wallbox, not to fail an entry whose inverter is polling fine.
        _LOGGER.debug(
            "%s: a wallbox answered at unit %s but its first read failed",
            entry.title,
            wallbox_unit,
        )
        return None, paired

    if (own := coordinator.own_serial) is not None and _wallbox_entry_for(hass, own):
        # Read at its own address by an entry of its own: not here as well.
        _LOGGER.debug(
            "%s: the wallbox behind this dongle has an entry of its own; "
            "it is read there, not here",
            entry.title,
        )
        _async_remove_wallbox_device(hass, entry, coordinator)
        return None, own

    _LOGGER.debug(
        "%s: wallbox on unit %s, model %s",
        entry.title,
        wallbox_unit,
        device.model or "not named",
    )
    return coordinator, None


def _wallbox_managed_by(hass: HomeAssistant, entry: SungrowConfigEntry) -> str | None:
    """Return the serial of the wallbox entry that names this inverter, or None.

    The owner's answer in that wallbox's **Configure**: read from its options,
    so it holds whichever of the two entries loads first.
    """
    if not entry.unique_id:
        return None
    for other in hass.config_entries.async_entries(DOMAIN):
        if (
            other.data.get(CONF_KIND) == KIND_WALLBOX
            and other.unique_id
            and other.options.get(CONF_WALLBOX_MANAGED_BY) == entry.unique_id
        ):
            return other.unique_id
    return None


def _wallbox_entry_for(hass: HomeAssistant, serial: str) -> bool:
    """Whether a wallbox entry of its own exists for the wallbox with `serial`."""
    return any(
        other.data.get(CONF_KIND) == KIND_WALLBOX and other.unique_id == serial
        for other in hass.config_entries.async_entries(DOMAIN)
    )


@callback
def _async_remove_wallbox_device(
    hass: HomeAssistant,
    entry: SungrowConfigEntry,
    coordinator: SungrowWallboxCoordinator,
) -> None:
    """Remove the wallbox sub-device this inverter entry made, if there is one.

    Its identifier is the one `SungrowSubDeviceCoordinator.device_info` builds:
    the inverter's serial and the kind. Built here, because `device_info` needs
    runtime data this setup has not stored yet.
    """
    registry = dr.async_get(hass)
    identifier = (DOMAIN, f"{coordinator.inverter_serial}-{coordinator.kind}")
    device = registry.async_get_device_by_identifier(identifier, entry.entry_id)
    if device is not None:
        registry.async_remove_device(device.id)


async def async_energybridge(
    hass: HomeAssistant,
    entry: SungrowConfigEntry,
    inverter: SungrowInverter,
    intervals: dict[str, int],
    bridge_unit: int | None,
) -> SungrowEnergyBridgeCoordinator | None:
    """Poll the EnergyBridge the sweep found behind this inverter's dongle, or not.

    An EB80S answers at unit 3 as the Sungrow meter block from 4096 (#806);
    the dongle at #839 forwards an EB80T at 4, after two packs. Found by its
    device code (input 4127), not by the block's start, whose second word is
    the serial's first. Finding nothing is the common case, and so is a
    bridge dead in an outage; neither fails the entry.
    """
    if bridge_unit is None:
        _LOGGER.debug("%s: no EnergyBridge on this endpoint", entry.title)
        return None
    unit = unit_factory(hass, entry)(bridge_unit)
    device = polled(SungrowEnergyBridge(unit, bridge_unit))
    coordinator = SungrowEnergyBridgeCoordinator(
        hass,
        entry,
        device,
        inverter,
        timedelta(seconds=intervals.get("fast", DEFAULT_INTERVALS["fast"])),
    )
    try:
        await coordinator.async_config_entry_first_refresh()
    except ConfigEntryNotReady:
        _LOGGER.debug(
            "%s: an EnergyBridge answered at unit %s but its first read failed",
            entry.title,
            bridge_unit,
        )
        return None
    _LOGGER.debug(
        "%s: EnergyBridge on unit %s, model %s",
        entry.title,
        bridge_unit,
        device.model or "not named",
    )
    return coordinator
