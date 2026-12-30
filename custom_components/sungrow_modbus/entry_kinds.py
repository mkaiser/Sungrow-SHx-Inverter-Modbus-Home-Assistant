"""Setting up an entry that is no hybrid inverter.

An SG, a wallbox at its own address, an iHomeManager or Logger, a
microinverter, and a Site.
"""

from __future__ import annotations

from datetime import timedelta
from functools import partial
import logging
from typing import Any

from modbus_connection import ModbusError

from homeassistant.config_entries import (
    SIGNAL_CONFIG_ENTRY_CHANGED,
    ConfigEntry,
    ConfigEntryChange,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from sungrow_modbus import SungrowStringInverter
from sungrow_modbus.string_inverter import TIER_COMPONENTS as STRING_INVERTER_TIERS
from sungrow_modbus.wallbox.device import SungrowWallbox

from . import (
    cluster,
    interactive_diagnosis,
    recording,
    wallbox_address,
    wallbox_manager,
)
from .const import (
    CONF_KIND,
    CONF_UNIT_ID,
    CONF_WALLBOX_MANAGED_BY,
    DOMAIN,
    KIND_IHOMEMANAGER,
    KIND_WALLBOX,
    WALLBOX_TLS_UNIT,
)
from .coordinator import (
    SungrowConfigEntry,
    SungrowRuntimeData,
    SungrowStringInverterCoordinator,
    SungrowWallboxCoordinator,
)
from .diagnosis import DiagnosisRunner
from .entry_setup import (
    async_open_unit,
    async_options_changed,
    async_poll_tiers,
    async_read_identity,
    async_register_inverter,
    async_route,
    build_inputs,
    intervals_of,
    platforms,
    polled,
    refuse_another_device,
    refuse_nothing_to_poll,
)
from .texts import async_texts

_LOGGER = logging.getLogger(__name__)


async def async_setup_string_inverter(
    hass: HomeAssistant, entry: SungrowConfigEntry
) -> bool:
    """Set up an SG: its own map, read only, and none of the hybrid's machinery.

    No firmware gate, no capability table, no battery or wallbox probe, no
    YAML package ids and not the hybrid's capability test: each is built on
    the hybrid's map and means nothing here. Its own capability test is
    `documented_capability_test.py`. What it shares with a hybrid entry is the link,
    the device page, the tiers' intervals and the diagnosis.
    """
    unit = async_open_unit(hass, entry, entry.data[CONF_UNIT_ID])
    inverter = polled(SungrowStringInverter(unit, entry.data[CONF_UNIT_ID]))
    await async_read_identity(entry, inverter)

    coordinators = await async_poll_tiers(
        entry,
        STRING_INVERTER_TIERS,
        lambda tier, interval: SungrowStringInverterCoordinator(
            hass, entry, inverter, partial(inverter.async_update_tier, tier), interval
        ),
    )
    refuse_nothing_to_poll(entry, coordinators)

    entry.runtime_data = SungrowRuntimeData(
        {},
        intervals=intervals_of(entry),
        inverter_device_id=async_register_inverter(
            hass, entry, coordinators, await async_route(inverter)
        ),
        string_inverter=coordinators,
    )
    entry.runtime_data.diagnosis = DiagnosisRunner(hass, entry)
    entry.async_on_unload(entry.runtime_data.diagnosis.async_shutdown)
    recording.async_setup(hass, entry)
    if (steps := interactive_diagnosis.async_setup(hass, entry)) is not None:
        await steps.async_load()
    # Its own test's runs kept from before a restart, which auto repeat
    # decides by.
    await entry.runtime_data.diagnosis.async_load_documented_runs()
    # A run that never finished putting its settings back: reported, not
    # written, until the owner or the next run puts it back.
    from .documented_capability_test import async_check_leftover

    await async_check_leftover(hass, entry)
    entry.async_on_unload(entry.add_update_listener(async_options_changed))
    entry.runtime_data.built_from = build_inputs(entry)
    await hass.config_entries.async_forward_entry_setups(entry, platforms(entry))
    return True


async def async_setup_wallbox(hass: HomeAssistant, entry: SungrowConfigEntry) -> bool:
    """Set up a wallbox that is an entry of its own, at its own address.

    Modbus inside TLS on port 516, unit 248, read only. There is no inverter
    here: no tiers, no capabilities, no YAML package ids. The
    device is identified by the wallbox's **own** serial, which is read before
    anything else and without which nothing can be named.

    One that does not answer is tried at the other address it announced, if
    any, on Home Assistant's next retry (`wallbox_address`).
    """
    try:
        return await _async_setup_wallbox(hass, entry)
    except ConfigEntryNotReady:
        wallbox_address.async_use_other(hass, entry)
        raise


async def _async_setup_wallbox(hass: HomeAssistant, entry: SungrowConfigEntry) -> bool:
    """Set the wallbox up at the address its entry has now."""
    unit = async_open_unit(hass, entry, WALLBOX_TLS_UNIT)
    intervals = intervals_of(entry)
    coordinator = SungrowWallboxCoordinator(
        hass,
        entry,
        polled(SungrowWallbox(unit, WALLBOX_TLS_UNIT)),
        None,
        timedelta(seconds=intervals["fast"]),
    )
    await coordinator.async_config_entry_first_refresh()
    if coordinator.own_serial is None:
        raise ConfigEntryNotReady(
            translation_domain=DOMAIN,
            translation_key="identity_unread",
            translation_placeholders={
                "title": entry.title,
                "error": "the wallbox answered without a readable serial",
            },
        )
    refuse_another_device(entry, coordinator.own_serial)
    coordinator.on_silent = partial(_async_wallbox_silent, hass, entry)
    entry.runtime_data = SungrowRuntimeData(
        {}, intervals=intervals, wallbox=coordinator
    )
    # An inverter entry that read this wallbox through its dongle gives it up.
    _async_reload_inverters_of(hass, coordinator.own_serial)
    # A diagnosis and a capability test of its own, so a wallbox owner can
    # report from here and its controls can be measured.
    from .wallbox_diagnosis import WallboxDiagnosisRunner

    runner = WallboxDiagnosisRunner(hass, entry)
    entry.runtime_data.diagnosis = runner
    entry.async_on_unload(runner.async_shutdown)
    recording.async_setup(hass, entry)
    await runner.async_load_ledger()
    await async_check_wallbox_capability_test(hass, entry)
    # What the other entries say about who controls it is read anew with every
    # poll: they load, change and are detached while this one runs.
    await async_texts(hass)
    check_manager = partial(wallbox_manager.async_poll, hass, entry)
    check_manager()
    entry.async_on_unload(coordinator.async_add_listener(check_manager))
    entry.async_on_unload(partial(wallbox_manager.async_forget, hass, entry))
    answered = {"named": entry.options.get(CONF_WALLBOX_MANAGED_BY)}
    entry.async_on_unload(
        entry.add_update_listener(partial(_async_wallbox_options_changed, answered))
    )
    await hass.config_entries.async_forward_entry_setups(entry, platforms(entry))
    return True


@callback
def _async_wallbox_silent(hass: HomeAssistant, entry: SungrowConfigEntry) -> None:
    """Set the entry up at the wallbox's other address, where it has one."""
    if wallbox_address.async_use_other(hass, entry):
        hass.config_entries.async_schedule_reload(entry.entry_id)


async def async_check_wallbox_capability_test(
    hass: HomeAssistant, entry: SungrowConfigEntry
) -> None:
    """Raise a repair for a wallbox test that did not put everything back.

    As for the inverter's test, and not repaired here: setup never writes. A
    run that ended without its restore -- Home Assistant restarted, the link
    went away -- leaves its snapshot, and the owner has to know before the
    car does not charge.
    """
    from .repairs import async_clear_wallbox, async_raise_wallbox
    from .wallbox_capability_test import async_leftover

    leftover = await async_leftover(hass, entry)
    if leftover is None:
        async_clear_wallbox(hass, entry)
        return
    _LOGGER.warning(
        "%s: a wallbox capability test did not finish putting things back. "
        "See Settings -> Repairs.",
        entry.title,
    )
    await async_raise_wallbox(hass, entry, leftover)


async def _async_wallbox_options_changed(
    answered: dict[str, str | None], hass: HomeAssistant, entry: SungrowConfigEntry
) -> None:
    """Set up anew the inverters a change of `CONF_WALLBOX_MANAGED_BY` concerns.

    Each inverter entry decides at setup whether it manages this wallbox
    (`_wallbox_managed_by`), so the one named before and the one named now
    are reloaded -- and only when the answer changed: the wallbox entry reads
    its other options as it goes, and an inverter holding the wallbox through
    its dongle is not set up anew for a change to the test's cap.
    """
    wallbox_manager.async_check(hass, entry)
    before, named = answered["named"], entry.options.get(CONF_WALLBOX_MANAGED_BY)
    if before == named:
        return
    answered["named"] = named
    for other in hass.config_entries.async_entries(DOMAIN):
        if other.unique_id and other.unique_id in (before, named):
            hass.config_entries.async_schedule_reload(other.entry_id)


@callback
def _async_reload_inverters_of(hass: HomeAssistant, serial: str) -> None:
    """Reload the inverter entries that read the wallbox with `serial` themselves.

    Called when that wallbox's own entry is set up, so the inverter entry
    gives it up without a restart.
    """
    for other in hass.config_entries.async_entries(DOMAIN):
        runtime = getattr(other, "runtime_data", None)
        wallbox = getattr(runtime, "wallbox", None)
        if (
            other.data.get(CONF_KIND) != KIND_WALLBOX
            and wallbox is not None
            and wallbox.own_serial == serial
        ):
            hass.config_entries.async_schedule_reload(other.entry_id)


async def async_setup_unit_247(hass: HomeAssistant, entry: SungrowConfigEntry) -> bool:
    """Set up an iHomeManager or a Logger: its diagnosis, and its readings.

    Unit 247, on the port the search found it on, plain or inside TLS. Neither
    device documents a serial, so the entry's unique id (kind, host and port)
    names the device. Asked what it is once here, so an entry whose device no
    longer answers waits rather than offering a diagnosis of nothing; a link
    down is not a refusal, and is retried. An iHomeManager's readings are
    polled as well (`ihomemanager.py`); a Logger, which no unit has answered
    yet, shows its diagnosis only.
    """
    from sungrow_modbus import MANUFACTURER, ihomemanager, logger
    from sungrow_modbus.discovery import IHOMEMANAGER_UNIT, async_identify_unit_247_on

    from .device_diagnosis import (
        DeviceDiagnosisRunner,
        unit_247_builder,
        unit_247_summary,
    )

    kind = entry.data[CONF_KIND]
    unit = async_open_unit(hass, entry, IHOMEMANAGER_UNIT)
    identity = await async_identify_unit_247_on(unit)
    if identity is None or identity.kind != kind:
        raise ConfigEntryNotReady(
            translation_domain=DOMAIN,
            translation_key="setup_unreachable",
            translation_placeholders={
                "title": entry.title,
                "error": f"no {kind} answered at unit {IHOMEMANAGER_UNIT}",
            },
        )
    assert entry.unique_id is not None
    polled_device = (
        await _async_read_ihomemanager(entry, unit)
        if kind == KIND_IHOMEMANAGER
        else None
    )
    version = None if polled_device is None else polled_device.software_version
    info = dr.DeviceInfo(
        identifiers={(DOMAIN, entry.unique_id)},
        manufacturer=MANUFACTURER,
        model=identity.model,
        name=entry.title,
        **({"sw_version": version} if version else {}),
    )
    entry.runtime_data = SungrowRuntimeData({}, device=(entry.unique_id, info))
    if polled_device is not None:
        entry.runtime_data.ihomemanager = await _async_ihomemanager_coordinators(
            hass, entry, polled_device, info
        )
    package = ihomemanager if kind == KIND_IHOMEMANAGER else logger
    runner = DeviceDiagnosisRunner(
        hass, entry, unit_247_builder(entry, unit, package), unit_247_summary
    )
    entry.runtime_data.diagnosis = runner
    entry.async_on_unload(runner.async_shutdown)
    recording.async_setup(hass, entry, unit)
    if (steps := interactive_diagnosis.async_setup(hass, entry, unit)) is not None:
        await steps.async_load()
    # An iHomeManager's own test: its kept runs, and a run that never finished
    # putting its settings back, reported and not written.
    await runner.async_load_ledger()
    from .documented_capability_test import async_check_leftover

    await async_check_leftover(hass, entry)
    await hass.config_entries.async_forward_entry_setups(entry, platforms(entry))
    return True


def _reload_on_change(entry: SungrowConfigEntry) -> None:
    """Reload a microinverter's entry when its address changes.

    A move in the flow (`config_flow_entry.async_step_move`) changes the data
    of a loaded entry and leaves the reload to this listener; without it the
    entry would go on asking the old address until a restart. What is at unit
    247 is moved by its own reconfigure step, which reloads by itself.
    """
    entry.async_on_unload(entry.add_update_listener(async_options_changed))
    entry.runtime_data.built_from = build_inputs(entry)


async def async_setup_micro_inverter(
    hass: HomeAssistant, entry: SungrowConfigEntry
) -> bool:
    """Set up a microinverter: its diagnosis, and nothing measured yet.

    Asked what it is once here, by its model text and serial, so an entry
    whose unit is offline -- every night, by Sungrow's manual -- waits and is
    retried rather than offering a diagnosis of nothing. Another serial at the
    address is another unit, and waits too.
    """
    from sungrow_modbus import MANUFACTURER, micro_inverter
    from sungrow_modbus.discovery import async_identify_micro_on

    from .device_diagnosis import (
        DeviceDiagnosisRunner,
        micro_inverter_summary,
        unit_247_builder,
    )

    unit = async_open_unit(hass, entry, entry.data[CONF_UNIT_ID])
    identity = await async_identify_micro_on(unit)
    if identity is None or identity.serial != entry.unique_id:
        raise ConfigEntryNotReady(
            translation_domain=DOMAIN,
            translation_key="setup_unreachable",
            translation_placeholders={
                "title": entry.title,
                "error": "the microinverter did not answer; it is offline at night",
            },
        )
    assert entry.unique_id is not None
    info = dr.DeviceInfo(
        identifiers={(DOMAIN, entry.unique_id)},
        manufacturer=MANUFACTURER,
        model=identity.model,
        name=entry.title,
    )
    entry.runtime_data = SungrowRuntimeData({}, device=(entry.unique_id, info))
    runner = DeviceDiagnosisRunner(
        hass,
        entry,
        unit_247_builder(entry, unit, micro_inverter),
        micro_inverter_summary,
    )
    entry.runtime_data.diagnosis = runner
    entry.async_on_unload(runner.async_shutdown)
    recording.async_setup(hass, entry, unit)
    firmware = await _async_micro_firmware(unit)
    if (
        steps := interactive_diagnosis.async_setup(hass, entry, unit, firmware)
    ) is not None:
        await steps.async_load()
    _reload_on_change(entry)
    await hass.config_entries.async_forward_entry_setups(entry, platforms(entry))
    return True


async def _async_micro_firmware(unit: Any) -> str | None:
    """Return a microinverter's firmware text, or None where it did not answer.

    What its guided steps' kept runs are filed under (`kept_firmware`); a unit
    that leaves it unread keeps them under no firmware rather than failing setup.
    """
    from sungrow_modbus.diagnosis import word_reader
    from sungrow_modbus.micro_inverter.registers import MicroInverterIdentity

    field = MicroInverterIdentity.declared_fields["firmware"]
    try:
        words = await word_reader(unit)("input", field.address, field.count)
    except (ModbusError, TimeoutError, OSError):
        return None
    text = field.decode(list(words))
    return text if isinstance(text, str) and text else None


async def _async_read_ihomemanager(entry: SungrowConfigEntry, unit: Any) -> Any:
    """Bind an iHomeManager and read what it is, its software version included.

    Read once before its device is registered, so the device page carries the
    version from the start; `slowest` keeps it fresh afterwards.
    """
    from sungrow_modbus.ihomemanager import SungrowIHomeManager

    device = polled(SungrowIHomeManager(unit))
    try:
        await device.async_update_tier("slowest")
    except ModbusError as err:
        raise ConfigEntryNotReady(
            translation_domain=DOMAIN,
            translation_key="setup_unreachable",
            translation_placeholders={"title": entry.title, "error": str(err)},
        ) from err
    return device


async def _async_ihomemanager_coordinators(
    hass: HomeAssistant, entry: SungrowConfigEntry, device: Any, info: dr.DeviceInfo
) -> dict[str, Any]:
    """Poll an iHomeManager by tier: its coordinators, by component."""
    from sungrow_modbus.ihomemanager import TIER_COMPONENTS

    from .ihomemanager import SungrowIHomeManagerCoordinator

    return await async_poll_tiers(
        entry,
        TIER_COMPONENTS,
        lambda tier, interval: SungrowIHomeManagerCoordinator(
            hass, entry, device, tier, interval, info
        ),
    )


async def async_setup_site(hass: HomeAssistant, entry: SungrowConfigEntry) -> bool:
    """Set up a Site: no connection, and no `runtime_data`.

    Nothing here waits for an inverter. The sensors follow the members'
    entries (`site.py`), which may load later, or again.
    """
    await cluster.async_take_over_corrected(hass, entry)
    cluster.async_check_members(hass, entry)
    cluster.async_adopt_external(hass, entry)
    entry.async_on_unload(entry.add_update_listener(_async_site_changed))
    # One diagnosis for the cluster, run by the members' own runners
    # (`site_diagnosis.py`); it follows each member as it loads.
    from . import site_diagnosis

    diagnosis = site_diagnosis.site_diagnosis(hass, entry)

    @callback
    def _changed(_change: ConfigEntryChange, other: ConfigEntry) -> None:
        if other.domain != DOMAIN:
            return
        if other.entry_id != entry.entry_id:
            cluster.async_check_members(hass, entry)
            cluster.async_adopt_external(hass, entry)
        if other.unique_id in diagnosis.serials():
            diagnosis.async_follow()
            diagnosis.async_notify()

    entry.async_on_unload(
        async_dispatcher_connect(hass, SIGNAL_CONFIG_ENTRY_CHANGED, _changed)
    )
    entry.async_on_unload(lambda: site_diagnosis.async_unload(hass, entry))
    await hass.config_entries.async_forward_entry_setups(entry, platforms(entry))
    return True


async def _async_site_changed(hass: HomeAssistant, entry: SungrowConfigEntry) -> None:
    """Reload a Site whose owner named other inverters or sensors."""
    await hass.config_entries.async_reload(entry.entry_id)
