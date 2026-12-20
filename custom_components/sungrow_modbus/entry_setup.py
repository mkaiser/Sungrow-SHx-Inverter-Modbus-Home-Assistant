"""What setting up an entry takes, whatever device it is for.

The platforms each kind forwards, the link and its units, the identity read,
the poll tiers, the device page and the reload on an option. `__init__.py` is a
hybrid's setup, `entry_kinds.py` every other kind's, and `entry_subdevices.py`
what is found behind a hybrid.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from datetime import timedelta
import logging
from typing import Any

from modbus_connection import (
    ModbusConnectionError,
    ModbusError,
    ModbusTcpParams,
    ModbusTlsParams,
    ModbusUnit,
)

from homeassistant.components.modbus import async_get_unit
from homeassistant.const import CONF_HOST, CONF_PORT, Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryError, ConfigEntryNotReady
from homeassistant.helpers import device_registry as dr, issue_registry as ir
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from sungrow_modbus import DEFAULT_INTERVALS, Inverter
from sungrow_modbus.addresses import DIRECT_ONLY_PROBE
from sungrow_modbus.device import RefusalMemory
from sungrow_modbus.document_privacy import stand_in

from .const import (
    CONF_CLUSTER_ASKED,
    CONF_EXPORT_WRITE_SCALE,
    CONF_EXPORT_WRITE_SCALE_FIRMWARE,
    CONF_EXPORT_WRITE_SCALE_PROBE,
    CONF_INTERVALS,
    CONF_KIND,
    CONF_MODE,
    CONF_SILENT_UNITS,
    CONF_TLS,
    DIAGNOSIS_ONLY_KINDS,
    DOCS_URL,
    DOMAIN,
    INTERVAL_NEVER,
    KIND_IHOMEMANAGER,
    KIND_SITE,
    KIND_STRING_INVERTER,
    KIND_WALLBOX,
    MODE_DEVICES,
    MODE_DIAGNOSTICS,
)
from .coordinator import InverterCoordinator, SungrowConfigEntry
from .diagnosis_settings import RUN_OPTIONS
from .links import link_params
from .route import async_direct, connection_text, route_key, web_interface
from .texts import async_cached_texts

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.NUMBER,
    Platform.SELECT,
    Platform.SENSOR,
    Platform.SWITCH,
    Platform.TIME,
]

#: What a diagnostics-only entry sets up: the diagnosis's mode select, its
#: buttons, the skip switch and the sensors that watch the runs, and nothing
#: else.
#:
#: Not nothing, because the diagnosis lives on the device page, and a device
#: reaches the registry only when an entity carrying its `device_info` is
#: added -- an entry with no entities has no page to put a button on. The
#: platforms themselves decide what to build in this mode -- `sensor.py` adds
#: the diagnosis's and returns.
#:
#: An ordinary entry forwards these platforms too and gets the same entities
#: on top of its readings, so the owners best placed to measure what a model
#: answers can do it from the entry they already have. They are
#: diagnostic-category entities, which Home Assistant files under their own
#: heading and keeps out of the automatic dashboard.
DIAGNOSTIC_PLATFORMS: list[Platform] = [
    Platform.BUTTON,
    Platform.SELECT,
    Platform.SENSOR,
    Platform.SWITCH,
]

#: What an ordinary SG entry sets up: its readings, the diagnosis, and its
#: power limit as a number where a write was watched (`number.py`). Otherwise
#: only its capability test writes, with the owner's leave
#: (`documented_capability_test.py`), so the button, select and switch
#: platforms are here for the diagnosis's own entities, and `button.py`,
#: `select.py` and `switch.py` return before the commands and the settings.
#: The diagnosis is the point of an SG entry as much as the readings are:
#: eight of them have been measured, against eighty hybrids.
STRING_INVERTER_PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.NUMBER,
    Platform.SELECT,
    Platform.SENSOR,
    Platform.SWITCH,
]

#: What an iHomeManager, Logger or microinverter entry sets up: its diagnosis's buttons,
#: sensors and recording switch, which are also what gives it a device page.
UNIT_247_PLATFORMS: list[Platform] = [Platform.BUTTON, Platform.SENSOR, Platform.SWITCH]

#: An iHomeManager's, which also has a capability test: the mode select too.
IHOMEMANAGER_PLATFORMS: list[Platform] = [*UNIT_247_PLATFORMS, Platform.SELECT]

#: What a wallbox entry sets up: the readings its device carries, and its
#: diagnosis and capability test. Nothing writes outside that test, which
#: writes only with the owner's leave.
WALLBOX_PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.SELECT,
    Platform.SENSOR,
    Platform.SWITCH,
]


#: What a Site entry sets up: its sums.
SITE_PLATFORMS: list[Platform] = [Platform.BUTTON, Platform.SELECT, Platform.SENSOR]


def platforms(entry: SungrowConfigEntry) -> list[Platform]:
    """Return what this entry forwards, so setup and unload cannot disagree."""
    if entry.data.get(CONF_KIND) == KIND_SITE:
        return SITE_PLATFORMS
    if entry.data.get(CONF_KIND) == KIND_IHOMEMANAGER:
        return IHOMEMANAGER_PLATFORMS
    if entry.data.get(CONF_KIND) in DIAGNOSIS_ONLY_KINDS:
        return UNIT_247_PLATFORMS
    if (
        entry.data.get(CONF_KIND) != KIND_WALLBOX
        and entry.data.get(CONF_MODE, MODE_DEVICES) == MODE_DIAGNOSTICS
    ):
        return DIAGNOSTIC_PLATFORMS
    if entry.data.get(CONF_KIND) == KIND_STRING_INVERTER:
        return STRING_INVERTER_PLATFORMS
    if entry.data.get(CONF_KIND) == KIND_WALLBOX:
        return WALLBOX_PLATFORMS
    return PLATFORMS


def intervals_of(entry: SungrowConfigEntry) -> dict[str, int]:
    """Return seconds per tier: the owner's, else the YAML package's own."""
    return {**DEFAULT_INTERVALS, **entry.options.get(CONF_INTERVALS, {})}


def link_params_of(entry: SungrowConfigEntry) -> ModbusTcpParams | ModbusTlsParams:
    """Return the endpoint an inverter entry talks to: plain, or inside TLS."""
    return link_params(
        entry.data[CONF_HOST],
        entry.data[CONF_PORT],
        tls=entry.data.get(CONF_TLS, False),
    )


@callback
def async_open_unit(
    hass: HomeAssistant,
    entry: SungrowConfigEntry,
    unit_id: int,
    params: ModbusTcpParams | ModbusTlsParams | None = None,
) -> ModbusUnit:
    """Return a unit on this entry's endpoint, or on `params`.

    Every unit an entry's setup opens comes from here, so a test replaces one
    name.
    """
    return async_get_unit(hass, entry, params or link_params_of(entry), unit_id)


@callback
def unit_factory(
    hass: HomeAssistant, entry: SungrowConfigEntry
) -> Callable[[int], ModbusUnit]:
    """Return "give me this endpoint's unit N", for the probes that sweep ids.

    Both probes need it because **which unit id answers depends on the
    transport**: an SBR answers 200 on an inverter's own LAN port and 2 through
    a WiNet-S, and a wallbox answers 3 only through the dongle. So neither
    device can be asked for at a fixed address; each has to try the ids its
    library knows, and each needs a way to get a unit for an id it has not
    tried yet.

    Every unit it hands back is on the same host and port, which is the point:
    one config entry is one inverter reached through one endpoint, and
    everything pointed at it shares one serialized connection rather than
    competing for a Sungrow's few sessions.
    """
    return lambda unit_id: async_open_unit(hass, entry, unit_id)


def polled[DeviceT: RefusalMemory](device: DeviceT) -> DeviceT:
    """Mark a device this entry polls: a block refused from the start is skipped.

    A WiNet-S refuses some blocks on every poll, with 0x02, an answer; asking
    again until the entry reloads only spends its few sessions
    (`sungrow_modbus.device.RefusalMemory`). The coordinator logs it at debug.
    """
    device.skip_refused = True
    return device


async def async_read_identity(entry: SungrowConfigEntry, inverter: Inverter) -> str:
    """Read the identity block, hybrid or SG, and return the serial, or raise.

    The two failures are the ones `__init__._async_connect` describes.
    """
    # Identity is read once and never polled: it cannot change while the
    # entry is loaded, and entities need the serial number to exist first.
    try:
        await inverter.async_update_identity()
    except ModbusConnectionError as err:
        raise ConfigEntryNotReady(
            translation_domain=DOMAIN,
            translation_key="setup_unreachable",
            translation_placeholders={"title": entry.title, "error": str(err)},
        ) from err
    except ModbusError as err:
        raise ConfigEntryNotReady(
            translation_domain=DOMAIN,
            translation_key="identity_unread",
            translation_placeholders={"title": entry.title, "error": str(err)},
        ) from err

    # The config flow refuses the same case at setup; this covers a device
    # that changed its mind, or an entry restored from a backup.
    serial = inverter.serial_number
    if serial is None:
        raise ConfigEntryError(
            translation_domain=DOMAIN,
            translation_key="no_serial",
            translation_placeholders={"title": entry.title},
        )
    refuse_another_device(entry, serial)
    return serial


def refuse_another_device(entry: SungrowConfigEntry, serial: str) -> None:
    """Raise `ConfigEntryNotReady` when the device answering is not this entry's.

    An inverter's or a wallbox's entry has its device's serial as unique id.
    A house whose DHCP swaps two inverters' addresses would otherwise have
    entry A poll inverter B, create B's unique ids under A with A's legacy
    slot, and collide with B's own entry; a wallbox entry would adopt another
    wallbox the same way. Nothing is created, Home Assistant retries, and DHCP
    discovery moving the entry to its device's new address recovers it. The
    message names both devices by stand-in, never by serial.
    """
    if not entry.unique_id or serial == entry.unique_id:
        return
    raise ConfigEntryNotReady(
        translation_domain=DOMAIN,
        translation_key="another_device_answers",
        translation_placeholders={
            "title": entry.title,
            "answering": stand_in(serial),
            "expected": stand_in(entry.unique_id),
        },
    )


async def async_poll_tiers[CoordinatorT: DataUpdateCoordinator[Any]](
    entry: SungrowConfigEntry,
    tiers: Mapping[str, tuple[str, ...]],
    build: Callable[[str, timedelta], CoordinatorT],
) -> dict[str, CoordinatorT]:
    """Build one coordinator per poll tier, refresh each once, key them by component.

    A tier set to never gets no coordinator, and its entities are therefore not
    created. That is the point of the setting: a Sungrow accepts very few
    Modbus connections, and the cheapest way to stop competing for one is to
    stop asking for data nobody looks at.
    """
    intervals = intervals_of(entry)
    coordinators: dict[str, CoordinatorT] = {}
    for tier, components in tiers.items():
        if intervals[tier] == INTERVAL_NEVER:
            _LOGGER.debug(
                "%s: tier %s is set to never, not polling it", entry.title, tier
            )
            continue
        coordinator = build(tier, timedelta(seconds=intervals[tier]))
        await coordinator.async_config_entry_first_refresh()
        for component in components:
            coordinators[component] = coordinator
    return coordinators


def refuse_nothing_to_poll(
    entry: SungrowConfigEntry, coordinators: Mapping[str, Any]
) -> None:
    """Raise when every tier is set to never.

    The one setting that cannot be honoured: an entry that reads nothing has
    nothing to offer, so it is refused with the sentence that says how to
    undo it.
    """
    if not coordinators:
        raise ConfigEntryError(
            translation_domain=DOMAIN,
            translation_key="nothing_to_poll",
            translation_placeholders={"title": entry.title},
        )


async def async_route(inverter: Any) -> str | None:
    """Measure the path once, at setup (`route.route_key`).

    This entry's own answer, and nowhere else's. The config flow measured the
    same address minutes earlier and can disagree -- through a Modbus proxy it
    reads 6100 where this does not -- and the flow's answer is deliberately
    not carried in: it was taken by another session, and an entry that prints
    a path it never read is stating as fact what it could not confirm. Where
    6100 says nothing the sensor says unknown, which is true, and nothing is
    gated on it. Asked before any unit that may stay silent: behind a Modbus
    proxy the question right after one is lost
    (`.wiki/wiki/queries/does-a-modbus-proxy-carry-6100.md`).
    """
    direct = await async_direct(inverter.async_read(DIRECT_ONLY_PROBE))
    try:
        module = inverter.field("communication_module_firmware_version")
    except (AttributeError, KeyError):
        module = None
    return route_key(direct, module if isinstance(module, str) else None)


@callback
def async_register_inverter(
    hass: HomeAssistant,
    entry: SungrowConfigEntry,
    coordinators: Mapping[str, InverterCoordinator[Any]],
    route: str | None = None,
) -> str:
    """Put the inverter in the device registry before any entity, and return its id.

    Up front because a battery or a wallbox names the inverter it hangs off
    by **device id** (`via_device_id`), and that id exists only once the
    inverter is registered. Left to the platforms, a sub-device's entities
    could be added before the inverter's. Core's `sofar` does the same.
    """
    # The address, and the path 6100 measured, under the firmware on the
    # device page; every coordinator carries it, so every entity agrees.
    connection = connection_text(entry, route, async_cached_texts(hass))
    link = web_interface(entry, route)
    for coordinator in coordinators.values():
        coordinator.connection = connection
        coordinator.route = route
        coordinator.web_interface = link
    device_info = next(iter(coordinators.values())).device_info
    return (
        dr.async_get(hass)
        .async_get_or_create(config_entry_id=entry.entry_id, **device_info.as_dict())
        .id
    )


#: Raised while this is a preview, and taken out when it is not.
#:
#: The version number says the same thing to a machine -- a PEP 440
#: pre-release is one `pip` will not install without `--pre` -- and the
#: integration's name says it in the Add integration dialog. Neither is read
#: by somebody who already has it running, and this is: one line in Settings >
#: Repairs, which is where a tester looks when they wonder what is going on.
#:
#: Not fixable, because there is nothing to fix; it is a statement, and it
#: goes away when the preview does.
PREVIEW_ISSUE = "preview_release"


def async_preview_notice(hass: HomeAssistant) -> None:
    """Say once, where a tester will see it, that names may still change."""
    ir.async_create_issue(
        hass,
        DOMAIN,
        PREVIEW_ISSUE,
        is_fixable=False,
        severity=ir.IssueSeverity.WARNING,
        translation_key=PREVIEW_ISSUE,
        learn_more_url=f"{DOCS_URL}entity_names.md",
    )


async def async_options_changed(hass: HomeAssistant, entry: SungrowConfigEntry) -> None:
    """Reload, because the options decide how the entry is built.

    Except when nothing setup reads has changed. The export limit's write
    scale is stored in `data` by the entity, in the middle of a write, and a
    reload there would tear the entity down under its own service call.
    """
    built_from = entry.runtime_data.built_from
    if built_from is not None and built_from == build_inputs(entry):
        return
    await hass.config_entries.async_reload(entry.entry_id)


def build_inputs(entry: SungrowConfigEntry) -> tuple[dict[str, Any], dict[str, Any]]:
    """Return what setup builds an entry from: everything but what it never reads."""
    measured = {
        CONF_EXPORT_WRITE_SCALE,
        CONF_EXPORT_WRITE_SCALE_FIRMWARE,
        CONF_EXPORT_WRITE_SCALE_PROBE,
        CONF_SILENT_UNITS,
    }
    data = {k: v for k, v in entry.data.items() if k not in measured}
    # And the diagnosis's options, read when a run starts: a reload would end
    # a collection that is between two runs. What the owner was asked about a
    # cluster is for the next question only.
    unread = {*RUN_OPTIONS, CONF_CLUSTER_ASKED}
    options = {k: v for k, v in entry.options.items() if k not in unread}
    return data, options
