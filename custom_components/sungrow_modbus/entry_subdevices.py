"""The devices behind a hybrid's endpoint: a pack, a wallbox, an EnergyBridge.

Each is looked for at setup, and none of them fails the inverter's entry.
"""

from __future__ import annotations

from datetime import timedelta
import logging

from modbus_connection import ModbusError

from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers import device_registry as dr, entity_registry as er
from sungrow_modbus import DEFAULT_INTERVALS, SungrowInverter
from sungrow_modbus.battery import probe_units
from sungrow_modbus.battery.device import SungrowBattery
from sungrow_modbus.energybridge import (
    UNIT as ENERGYBRIDGE_UNIT,
    SungrowEnergyBridge,
    async_probe as energybridge_probe,
)
from sungrow_modbus.prober import Prober
from sungrow_modbus.wallbox import (
    UNITS as WALLBOX_UNITS,
    probe_units as wallbox_probe_units,
)
from sungrow_modbus.wallbox.device import SungrowWallbox

from .battery_descriptions import MODULE_DESCRIPTIONS
from .const import CONF_KIND, CONF_WALLBOX_MANAGED_BY, DOMAIN, KIND_WALLBOX
from .coordinator import (
    SungrowBatteryCoordinator,
    SungrowConfigEntry,
    SungrowEnergyBridgeCoordinator,
    SungrowWallboxCoordinator,
)
from .entry_setup import polled, unit_factory
from .route import pack_units

_LOGGER = logging.getLogger(__name__)


async def async_battery(
    hass: HomeAssistant,
    entry: SungrowConfigEntry,
    inverter: SungrowInverter,
    intervals: dict[str, int],
    prober: Prober,
    route: str | None = None,
) -> tuple[SungrowBatteryCoordinator | None, bool, tuple[int, ...]]:
    """Find a Sungrow pack on this endpoint and start polling it, or not.

    Which unit id it answers on is **not** a setting and is never asked. It
    moves with the transport rather than with the hardware -- 200 over the
    inverter's own LAN port, 2 through a WiNet-S, measured at three houses --
    so `battery.probe_units` looks for it, discriminating against a slave
    inverter, which also lives at unit 2 on a direct connection and answers a
    device type code where a pack does not.

    Finding nothing is the common case and not a failure. Most installations
    have no Sungrow pack, and a house on a dongle may have one this path does
    not reach. Either way the inverter's own battery entities are unaffected:
    they read the inverter's view of the pack, which is a different set of
    registers on a different unit.
    """
    try:
        pack_unit = await probe_units(prober, pack_units(route))
    except ModbusError as err:
        # Not fatal, and not even worth a warning. The inverter is already
        # set up and working; this is an optional device that did not answer.
        _LOGGER.debug("%s: could not probe for a battery pack: %s", entry.title, err)
        return None, False, ()

    if pack_unit is None:
        _LOGGER.debug("%s: no Sungrow battery pack on this endpoint", entry.title)
        return None, False, ()

    battery = polled(SungrowBattery(unit_factory(hass, entry)(pack_unit), pack_unit))
    coordinator = SungrowBatteryCoordinator(
        hass,
        entry,
        battery,
        inverter,
        timedelta(seconds=intervals.get("medium", DEFAULT_INTERVALS["medium"])),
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
        return None, False, ()

    _LOGGER.debug(
        "%s: battery pack on unit %s, cell data %s",
        entry.title,
        pack_unit,
        "present" if battery.has_cell_data else "absent on this path",
    )
    modules = battery.modules.fitted_modules
    # A module block that did not answer is asked again by the poll until it
    # does (`settle_modules`), and a pack that turns out to have more reloads
    # the entry (`SungrowSubDeviceCoordinator._async_recheck`).
    coordinator.poll_modules_wanted = _module_entity_enabled(hass, coordinator, modules)
    battery.poll_modules = coordinator.modules_unread or coordinator.poll_modules_wanted
    return coordinator, battery.has_cell_data, modules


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
                "sensor", DOMAIN, f"{coordinator.inverter_serial}_{description.key}"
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
    prober: Prober,
) -> tuple[SungrowWallboxCoordinator | None, str | None, int | None]:
    """Find the wallbox behind this inverter's dongle and poll it, or not.

    Unit 3 behind a WiNet-S, asked of the endpoint this entry already has.
    A wallbox never answers through the inverter's own LAN port. One with an
    address of its own is not read from here at all: the search offers it as
    an entry of its own (`async_setup_wallbox`), over TLS on port 516, and
    that is the path this integration prefers. Where such an entry exists for
    the same wallbox (its own serial), this entry leaves it out and removes
    the sub-device an earlier setup made, so one wallbox is one device.

    Returns the coordinator, or None; the serial of a wallbox left to its
    own entry, so that entry's removal can hand it back; and the unit a
    wallbox answered at, read here or not, which nothing else is asked at.

    The probe reads the model *name*, not the serial below it (input
    registers 21201-21206) and not the device type code: a name is
    self-validating where a code has to be matched against a three-entry
    table, and reading the name keeps a serial out of the probe entirely.

    Finding nothing is the common case and never fails the entry. Where
    nothing answers here but a wallbox entry names this inverter as the one
    that manages it (`CONF_WALLBOX_MANAGED_BY`, the owner's answer), that
    wallbox is left to its entry just as one found behind the dongle is: an
    inverter on its LAN cable never sees the wallbox on its bus.
    """
    paired = _wallbox_managed_by(hass, entry)
    unit_for = unit_factory(hass, entry)
    try:
        wallbox_unit = await wallbox_probe_units(prober, WALLBOX_UNITS)
    except ModbusError as err:
        _LOGGER.debug("%s: could not probe for a wallbox: %s", entry.title, err)
        return None, paired, None

    if wallbox_unit is None:
        _LOGGER.debug("%s: no Sungrow wallbox on this endpoint", entry.title)
        return None, paired, None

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
        return None, paired, wallbox_unit

    if (own := coordinator.own_serial) is not None and _wallbox_entry_for(hass, own):
        # Read at its own address by an entry of its own: not here as well.
        _LOGGER.debug(
            "%s: the wallbox behind this dongle has an entry of its own; "
            "it is read there, not here",
            entry.title,
        )
        _async_remove_wallbox_device(hass, entry, coordinator)
        return None, own, wallbox_unit

    _LOGGER.debug(
        "%s: wallbox on unit %s, model %s",
        entry.title,
        wallbox_unit,
        device.model or "not named",
    )
    return coordinator, None, wallbox_unit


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
    prober: Prober,
) -> SungrowEnergyBridgeCoordinator | None:
    """Find an EnergyBridge at unit 3 behind this inverter's dongle and poll it.

    An EB80S answers there as the Sungrow meter block from 4096 (#806), and
    a wallbox, which this is asked after, has unit 3 to itself where it
    answers. Asked by its device code (input 4127), not by the block's start,
    whose second word is the serial's first. Finding nothing is the common
    case, and so is a bridge dead in an outage; neither fails the entry.
    """
    unit = unit_factory(hass, entry)(ENERGYBRIDGE_UNIT)
    try:
        found = await energybridge_probe(prober(ENERGYBRIDGE_UNIT))
    except (ModbusError, TimeoutError, OSError) as err:
        _LOGGER.debug("%s: could not probe for an EnergyBridge: %s", entry.title, err)
        return None
    if not found:
        _LOGGER.debug("%s: no EnergyBridge on this endpoint", entry.title)
        return None
    device = polled(SungrowEnergyBridge(unit, ENERGYBRIDGE_UNIT))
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
            ENERGYBRIDGE_UNIT,
        )
        return None
    _LOGGER.debug(
        "%s: EnergyBridge on unit %s, model %s",
        entry.title,
        ENERGYBRIDGE_UNIT,
        device.model or "not named",
    )
    return coordinator
