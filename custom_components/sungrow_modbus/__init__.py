"""The Sungrow Modbus integration.

Built on the modernized Home Assistant Modbus architecture: this integration
collects its own connection details in its config flow and asks the modbus
integration for a unit, so several integrations pointed at the same inverter
share one serialized connection instead of competing for its few sessions.
"""

from __future__ import annotations

from functools import partial
import logging
from typing import Any

from modbus_connection import ModbusConnectionError, ModbusUnit

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers import (
    config_validation as cv,
    device_registry as dr,
    entity_registry as er,
    issue_registry as ir,
)
from homeassistant.helpers.typing import ConfigType
from sungrow_modbus import TIER_COMPONENTS, Capability, SungrowInverter
from sungrow_modbus.energybridge import UNIT as ENERGYBRIDGE_UNIT
from sungrow_modbus.hybrid_inverter.capabilities import grant, with_sungrow_battery
from sungrow_modbus.prober import Prober

from . import (
    cluster,
    grid_day,
    interactive_diagnosis,
    modes,
    recording,
    seen_trackers,
    silent_blocks,
    silent_units,
    subdevice_retry,
    wallbox_address,
)
from .const import (
    CHANNEL_2_GENERATOR,
    CHANNEL_2_NOT_SET,
    CONF_BATTERY_CAPACITY,
    CONF_ENTITY_IDS,
    CONF_EXTERNAL_SOURCES,
    CONF_KIND,
    CONF_METER_CHANNEL_2,
    CONF_MODE,
    CONF_UNIT_ID,
    DOMAIN,
    ENTITY_IDS_MIGRATE,
    ENTITY_IDS_MOVE,
    KIND_MICRO_INVERTER,
    KIND_SITE,
    KIND_STRING_INVERTER,
    KIND_WALLBOX,
    MODE_DEVICES,
    UNIT_247_KINDS,
)
from .coordinator import (
    SungrowConfigEntry,
    SungrowDataUpdateCoordinator,
    SungrowRuntimeData,
    diagnostics_only,
)
from .dashboard import async_register as async_register_dashboard
from .diagnosis import DiagnosisRunner
from .diagnosis_settings import tests_dongle_wallbox
from .download import async_register as async_register_download
from .entry_kinds import (
    async_check_wallbox_capability_test,
    async_setup_micro_inverter,
    async_setup_site,
    async_setup_string_inverter,
    async_setup_unit_247,
    async_setup_wallbox,
)
from .entry_setup import (
    DIAGNOSTIC_PLATFORMS,
    PLATFORMS,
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
    refuse_nothing_to_poll,
    unit_factory,
)
from .entry_subdevices import async_battery, async_energybridge, async_wallbox
from .external_descriptions import EXTERNAL_SENSORS
from .migration import (
    async_adopted_ids,
    async_claim_legacy_ids,
    async_claim_needs_history,
    async_legacy_ids_with_history,
    keys_for,
    stored_legacy_slot,
)
from .number_descriptions import NUMBER_DESCRIPTIONS
from .sensor_descriptions import SENSOR_DESCRIPTIONS
from .services import async_setup_services
from .texts import async_texts
from .websocket import async_register as async_register_websocket
from .write_owner import run_holds

_LOGGER = logging.getLogger(__name__)


#: This integration is not configurable from YAML, and says so.
#:
#: Required because `async_setup` exists -- it registers the four actions --
#: and hassfest asks any integration with one to declare what it accepts from
#: `configuration.yaml`. The honest declaration is nothing: a Sungrow endpoint
#: is set up through the config flow, which is the only path that can probe
#: for what answers. `cv.config_entry_only_config_schema` is the helper for
#: exactly that, and it turns a `sungrow_modbus:` block in YAML into a clear
#: error rather than a silent no-op.
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the actions, which belong to the integration not an entry.

    Registered once here rather than per entry: an action that targets a
    device does not need one registration per device, and re-registering
    on every reload would be a way to lose one.
    """
    async_setup_services(hass)
    # A notification is written from a callback, which cannot load them.
    await async_texts(hass)
    # The download view too, and for the same reason: one registration per
    # Home Assistant, not one per entry. Doing it here is what lets
    # `download.async_register` keep no state at all.
    async_register_download(hass)
    # The dashboard module likewise: one static path and one module URL.
    await async_register_dashboard(hass)
    async_register_websocket(hass)
    await modes.async_refresh(hass)
    return True


async def _async_connect(
    hass: HomeAssistant, entry: SungrowConfigEntry
) -> tuple[ModbusUnit, SungrowInverter, str]:
    """Open the shared unit and read the identity, or say why setup cannot go on.

    The two failures are deliberately different kinds. A link that will not
    answer is `ConfigEntryNotReady`, because it is about this moment and the
    next attempt may work; a device that answers without a serial number is
    `ConfigEntryError`, because every unique id downstream is built from that
    serial and retrying every thirty seconds forever would only fill the log.
    """
    unit = async_open_unit(hass, entry, entry.data[CONF_UNIT_ID])
    inverter = polled(SungrowInverter(unit))
    # A new device asks every block again; an old silence is no longer known.
    silent_blocks.async_clear(hass, entry)
    # The owner's capacity, for the battery charge sensors alone. Changing it
    # reloads the entry, which is what brings a new value here.
    inverter.derived.capacity_override_kwh = entry.options.get(CONF_BATTERY_CAPACITY)
    serial = await async_read_identity(entry, inverter)
    return unit, inverter, serial


async def _async_read_firmware(
    entry: SungrowConfigEntry, inverter: SungrowInverter
) -> tuple[str | None, str | None]:
    """Read both firmware strings, before the first poll and before capabilities.

    Firmware decides what is read at all -- one measured version closes the
    connection on blocks the first poll would otherwise ask for -- and what
    some entities may do. Knowing it after the first poll is too late for the
    first and a guess for the second.

    A string that does not answer is None, and setup carries on: an inverter
    that withholds its firmware is gated by nothing in either direction. A
    lost link is `ConfigEntryNotReady`, as for the identity just before.
    """
    try:
        report = await inverter.async_update_firmware()
    except ModbusConnectionError as err:
        raise ConfigEntryNotReady(
            translation_domain=DOMAIN,
            translation_key="firmware_unread",
            translation_placeholders={"title": entry.title, "error": str(err)},
        ) from err
    for name, failure in report.failed.items():
        _LOGGER.debug("%s: %s did not answer at setup: %s", entry.title, name, failure)
    _LOGGER.debug(
        "%s runs firmware %s",
        entry.title,
        " / ".join(v or "unknown" for v in inverter.firmware_strings),
    )
    return inverter.firmware_strings


async def _async_tier_coordinators(
    hass: HomeAssistant, entry: SungrowConfigEntry, inverter: SungrowInverter
) -> tuple[dict[str, int], dict[str, SungrowDataUpdateCoordinator]]:
    """Poll a hybrid by tier (`async_poll_tiers`), and return the intervals too.

    The intervals default to the YAML package's own 5, 10, 60 and 600 seconds,
    so somebody who changes nothing sees the freshness they are used to.
    """
    coordinators = await async_poll_tiers(
        entry,
        TIER_COMPONENTS,
        lambda tier, interval: SungrowDataUpdateCoordinator(
            hass, entry, inverter, partial(inverter.async_update_tier, tier), interval
        ),
    )
    refuse_nothing_to_poll(entry, coordinators)
    return intervals_of(entry), coordinators


async def _async_take_over_legacy_ids(
    hass: HomeAssistant,
    entry: SungrowConfigEntry,
    serial: str,
    capabilities: frozenset[Capability],
    style: str,
) -> None:
    """Claim the YAML package's entity ids, where the owner asked for that.

    To keep them, or to move their history on to device-scoped ids once the
    platforms are up (`id_changes.async_finish_move`).

    Called **before the platforms**, and that ordering is the whole mechanism:
    an entity registered on the YAML package's id continues its history,
    whereas renaming into that id afterwards is refused outright with nothing
    but a log line.

    Never for a diagnostics entry. Claiming an id is a change to somebody's
    registry made on behalf of entities that are not going to exist.
    Those entries carry `ENTITY_IDS_NEW`; the mode is checked as well, because
    the two must not be able to disagree.
    """
    if (
        style not in (ENTITY_IDS_MIGRATE, ENTITY_IDS_MOVE)
        or entry.data.get(CONF_MODE, MODE_DEVICES) != MODE_DEVICES
    ):
        return
    # Entities whose registry entry is gone but whose recorder rows are not;
    # claiming falls back to the un-renamed id for those.
    #
    # Asked of **this inverter's slot**, and both halves must use the same one.
    # Querying the unsuffixed history and then claiming suffixed ids from it
    # would let a second inverter take its own ids on the strength of the first
    # one's recorder rows -- a claim that looks justified and is supported by
    # nothing.
    slot = stored_legacy_slot(entry)
    if slot is None:
        # A numbered YAML slot existed and nothing tied this inverter to one,
        # so any legacy id here may be another inverter's history.
        _LOGGER.info(
            "%s claims no YAML package ids: which of its inverter slots this "
            "device was could not be determined",
            entry.title,
        )
        return
    recorded = await async_legacy_ids_with_history(hass, slot)
    if recorded is None and async_claim_needs_history(
        hass, entry, serial, capabilities
    ):
        # No answer is not "no history": an entity created now on a
        # device-scoped id is never claimed later, and the YAML package's
        # history would be left behind for good. Only while something is
        # still to be claimed, so an installation whose entities are all
        # registered does not wait on a database that will not answer.
        raise ConfigEntryNotReady(
            translation_domain=DOMAIN,
            translation_key="recorder_silent_at_claim",
            translation_placeholders={"title": entry.title},
        )
    with_history = keys_for(recorded or set(), slot)
    claimed = async_claim_legacy_ids(hass, entry, serial, capabilities, with_history)
    _LOGGER.info(
        "%s took over %d entity ids from the YAML package",
        entry.title,
        len(claimed),
    )
    if style == ENTITY_IDS_MOVE:
        from . import id_changes

        await id_changes.async_note_moving(hass, entry, claimed)


async def async_migrate_entry(hass: HomeAssistant, entry: SungrowConfigEntry) -> bool:
    """Bring an entry an older version stored up to this version's names."""
    from .entry_migration import async_migrate_entry as migrate

    return await migrate(hass, entry)


def _with_owned_channel_2(
    hass: HomeAssistant,
    entry: SungrowConfigEntry,
    inverter: Any,
    capabilities: frozenset[Capability],
) -> frozenset[Capability]:
    """Keep the meter's channel 2 where its owner said what is on it.

    The probe reads an all-zero channel as no channel (`ZERO_MEANS_ABSENT`),
    which a generator on it is at night: a restart then would drop the
    corrections built on it, and their entities. The owner's answer says the
    clamp is there, so any reading, 0 W included, keeps it; a channel that
    does not answer at all is still absent.
    """
    options = entry.options
    if entry.unique_id and (site := cluster.site_of(hass, entry.unique_id)) is not None:
        # The Site has the answer, where there is one.
        options = site.options
    if options.get(CONF_METER_CHANNEL_2, CHANNEL_2_NOT_SET) == CHANNEL_2_NOT_SET:
        return capabilities
    try:
        reading = inverter.field("meter_channel_2_total_active_power")
    except AttributeError:
        return capabilities
    if reading is None:
        return capabilities
    return capabilities | {Capability.METER_CHANNEL_2}


async def async_setup_entry(hass: HomeAssistant, entry: SungrowConfigEntry) -> bool:
    """Set up one entry: an inverter, another Sungrow device, or a Site."""
    if run_holds(hass, entry):
        # A capability test begun under the setup before this one is still
        # putting its settings back. Its hold on the controls went with that
        # setup's runtime, so entities set up now could write into its
        # restore, and its leftover would be reported as a repair while it is
        # being served. Home Assistant asks again.
        raise ConfigEntryNotReady(
            translation_domain=DOMAIN,
            translation_key="restore_in_progress",
            translation_placeholders={"title": entry.title},
        )
    if entry.data.get(CONF_KIND) == KIND_SITE:
        return await async_setup_site(hass, entry)
    if entry.data.get(CONF_KIND) == KIND_STRING_INVERTER:
        return await async_setup_string_inverter(hass, entry)
    if entry.data.get(CONF_KIND) == KIND_WALLBOX:
        return await async_setup_wallbox(hass, entry)
    if entry.data.get(CONF_KIND) in UNIT_247_KINDS:
        return await async_setup_unit_247(hass, entry)
    if entry.data.get(CONF_KIND) == KIND_MICRO_INVERTER:
        return await async_setup_micro_inverter(hass, entry)
    _unit, inverter, serial = await _async_connect(hass, entry)
    firmware = await _async_read_firmware(entry, inverter)

    await grid_day.async_restore(hass, entry, inverter)
    intervals, coordinators = await _async_tier_coordinators(hass, entry, inverter)

    # Probed after the first poll, not before: every optional block looks
    # absent until something has actually been read. A tracker seen before is
    # kept through a night's zeros, and one seen now is kept for the next.
    await seen_trackers.async_recall(hass, entry)
    inverter.seen = seen_trackers.kept(entry)
    capabilities = _with_owned_channel_2(hass, entry, inverter, inverter.capabilities())
    seen_trackers.async_keep(hass, entry, capabilities)
    _LOGGER.debug(
        "%s reports capabilities: %s",
        entry.title,
        ", ".join(sorted(c.value for c in capabilities)) or "none",
    )
    # Before any unit that may stay silent is asked: behind a proxy one such
    # question loses the next, and this one would then read as unknown.
    route = await async_route(inverter)
    prober = Prober(
        unit_factory(hass, entry),
        entry.data[CONF_UNIT_ID],
        silent_units.skipped(hass, entry, serial, route),
    )
    battery, battery_has_cells, battery_modules = await async_battery(
        hass, entry, inverter, intervals, prober, route
    )
    # Only now: the pack is on a unit of its own, which the inverter's
    # registers cannot see, and a Sungrow pack is what lets a battery's write bounds
    # come from its datasheet rather than from BMS current times voltage.
    capabilities = with_sungrow_battery(
        capabilities,
        pack_found=battery is not None,
        capacity_kwh=_capacity(inverter),
        battery_firmware=inverter.field("battery_firmware_version"),
    )
    wallbox, wallbox_elsewhere, wallbox_unit = await async_wallbox(
        hass, entry, inverter, intervals, prober
    )
    # Not where a wallbox answered at its unit, read here or left to an entry
    # of its own: the unit is the wallbox's, and the read would be wasted.
    energybridge = (
        await async_energybridge(hass, entry, inverter, intervals, prober)
        if wallbox_unit != ENERGYBRIDGE_UNIT
        else None
    )
    silent_units.async_keep(hass, entry, prober.silent, route)
    inverter_device_id = async_register_inverter(hass, entry, coordinators, route)

    clock_year = inverter.field("system_clock_year")
    style = str(entry.data.get(CONF_ENTITY_IDS))
    entry.runtime_data = SungrowRuntimeData(
        coordinators,
        capabilities,
        intervals,
        firmware=firmware,
        clock_year=clock_year if isinstance(clock_year, int) else None,
        output_type=inverter.output_type,
        inverter_device_id=inverter_device_id,
        battery=battery,
        wallbox=wallbox,
        wallbox_elsewhere=wallbox_elsewhere,
        energybridge=energybridge,
        energybridge_channel_2=energybridge is not None
        and energybridge.channel_2_counted,
        battery_has_cells=battery_has_cells,
        battery_modules=battery_modules,
        legacy_ids=style == ENTITY_IDS_MIGRATE,
        # Options rather than probed facts, and the only entities in this
        # integration whose existence an owner decides. Read here so a
        # platform sees a tuple and never the raw options dict; the entry
        # reloads when they change, which is what creates or removes the two
        # corrected entities.
        external_sources=tuple(entry.options.get(CONF_EXTERNAL_SOURCES, ())),
        channel_2_generator=(
            entry.options.get(CONF_METER_CHANNEL_2) == CHANNEL_2_GENERATOR
            and Capability.METER_CHANNEL_2 in capabilities
        ),
    )

    # The diagnosis's own state, and the view that hands the finished document
    # to whoever ran it. Both in every mode: a diagnostics entry is the one
    # that exists *for* this.
    entry.runtime_data.diagnosis = DiagnosisRunner(hass, entry)
    entry.async_on_unload(entry.runtime_data.diagnosis.async_shutdown)
    recording.async_setup(hass, entry)
    # Capability test runs kept from before a restart fold back in, so a
    # collection over a day survives one.
    await entry.runtime_data.diagnosis.async_load_ledger()
    # What this inverter's own kept runs watched work is granted as a firmware
    # entry would be, before any entity is made from the result.
    inverter.confirmed_here = entry.runtime_data.diagnosis.confirmed_here()
    capabilities = grant(capabilities, inverter.confirmed_here)
    entry.runtime_data.capabilities = capabilities

    _async_drop_unused_corrections(hass, entry, serial)
    _async_remove_retired_controls(hass, serial)
    _async_remove_replaced_twins(hass, serial, capabilities)

    await _async_take_over_legacy_ids(hass, entry, serial, capabilities, style)
    if entry.runtime_data.legacy_ids:
        entry.runtime_data.adopted_ids = async_adopted_ids(hass, entry)

    # Every option changes something decided during setup -- which tiers get a
    # coordinator, how often each is polled, what a battery's maximum is -- so
    # there is nothing an option can change without rebuilding this.
    entry.async_on_unload(entry.add_update_listener(async_options_changed))
    entry.runtime_data.built_from = build_inputs(entry)

    # Did a capability test stop halfway through putting things back? Checked
    # here rather than fixed here: writing a register during setup is exactly
    # what this integration does not do, so this raises a repair and the owner
    # confirming it is the explicit action that does the writing.
    await _async_check_capability_test(hass, entry)
    if tests_dongle_wallbox(entry):
        # The managed wallbox test this entry ran itself, on its own wallbox
        # behind the dongle: reported the same way, never written here.
        await async_check_wallbox_capability_test(hass, entry)

    # A diagnostics entry gets the diagnosis's buttons and sensors and no
    # readings. Everything above is what a diagnosis needs; the value platforms
    # are the part a contributor did not ask for. It is promoted from the
    # options flow, which is where the entity-ids question gets put.
    if diagnostics_only(entry):
        _LOGGER.info(
            "%s set up for diagnostics only: %d components polling, "
            "the diagnosis mode, start, stop and history controls, and no "
            "readings",
            entry.title,
            len(coordinators),
        )
        _async_remove_retired_diagnosis_entities(hass, entry)
        await hass.config_entries.async_forward_entry_setups(
            entry, DIAGNOSTIC_PLATFORMS
        )
        _async_tell_managed_wallbox(hass, entry)
        return True

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    subdevice_retry.async_setup(hass, entry, route)
    if (counters := coordinators.get("energy_input")) is not None:
        grid_day.async_keep(hass, entry, inverter, counters)
    _async_tell_managed_wallbox(hass, entry)
    await _async_settle_ids(hass, entry, serial, style)
    return True


async def _async_settle_ids(
    hass: HomeAssistant, entry: SungrowConfigEntry, serial: str, style: str
) -> None:
    """Finish a move to device-scoped ids, and raise the repair for changed ids.

    After the platforms are up: an entity's new id is made from the name and
    the device its platform gave it, and a fresh setup's pairs are the ids its
    entities really got.
    """
    from . import id_changes

    if style == ENTITY_IDS_MOVE:
        await id_changes.async_finish_move(hass, entry)
    await id_changes.async_check(hass, entry)
    if style not in (ENTITY_IDS_MIGRATE, ENTITY_IDS_MOVE):
        await id_changes.async_check_fresh(
            hass, entry, serial, stored_legacy_slot(entry)
        )
        return
    # A long gap before the first start restarts each adopted counter's sum.
    # Looked for and offered as a repair; never written by itself.
    from .energy_sums import async_setup as async_watch_energy_sums

    async_watch_energy_sums(hass, entry, serial)
    # Years the package itself left under an older id, offered the same way.
    from .split_history import async_setup as async_look_for_split_history

    async_look_for_split_history(hass, entry)


@callback
def _async_tell_managed_wallbox(
    hass: HomeAssistant, inverter: SungrowConfigEntry
) -> None:
    """Let the wallbox entry this inverter manages count its checks again.

    What that entry may test depends on this one being loaded, and it may have
    loaded first.
    """
    serial = inverter.runtime_data.wallbox_elsewhere
    if serial is None:
        return
    for other in hass.config_entries.async_loaded_entries(DOMAIN):
        if other.unique_id == serial:
            other.runtime_data.diagnosis.async_notify()


#: Controls no longer made, by domain and unique-id suffix. 13017's switch was
#: on where `low_soc_standby` is off: it goes rather than change its meaning
#: under an automation that uses it, and an action on it then fails out loud.
RETIRED_CONTROLS: tuple[tuple[str, str], ...] = (
    ("switch", "forced_startup_under_low_soc"),
)


@callback
def _async_remove_retired_controls(hass: HomeAssistant, serial: str) -> None:
    """Drop the controls another one replaced from the registry."""
    registry = er.async_get(hass)
    for domain, key in RETIRED_CONTROLS:
        entity_id = registry.async_get_entity_id(domain, DOMAIN, f"{serial}_{key}")
        if entity_id is not None:
            _LOGGER.warning(
                "%s was replaced by the switch Low-SoC standby, which is on "
                "where it was off; change what uses it",
                entity_id,
            )
            registry.async_remove(entity_id)


@callback
def _async_remove_replaced_twins(
    hass: HomeAssistant, serial: str, capabilities: frozenset[Capability]
) -> None:
    """Drop the sensor or number whose twin shows the register now.

    An update, a firmware or a cluster turns the one into the other, and what
    it was would stay on the device page, unavailable and under the same name.
    Only on a capability that is there: one a lost read left out drops nothing.
    """
    registry = er.async_get(hass)
    twins = [("sensor", d.key, d.replaced_by) for d in SENSOR_DESCRIPTIONS]
    twins += [("number", d.key, d.withheld_by) for d in NUMBER_DESCRIPTIONS]
    for domain, key, twin in twins:
        if twin is None or twin not in capabilities:
            continue
        entity_id = registry.async_get_entity_id(domain, DOMAIN, f"{serial}_{key}")
        if entity_id is not None:
            _LOGGER.info(
                "%s is gone: another entity of this device shows its value now. "
                "Its history stays; change what uses it",
                entity_id,
            )
            registry.async_remove(entity_id)


@callback
def _async_remove_retired_diagnosis_entities(
    hass: HomeAssistant, entry: SungrowConfigEntry
) -> None:
    """Drop the diagnosis buttons and switch the mode select replaced.

    Diagnostic entities with no history worth keeping; left in the registry
    they would sit on the device page as unavailable controls.
    """
    from .diagnosis_entities import RETIRED_ENTITIES

    serial = entry.runtime_data.inverter_coordinator.device.serial_number
    registry = er.async_get(hass)
    for domain, key in RETIRED_ENTITIES:
        entity_id = registry.async_get_entity_id(domain, DOMAIN, f"{serial}_{key}")
        if entity_id is not None:
            registry.async_remove(entity_id)


async def _async_check_capability_test(
    hass: HomeAssistant, entry: SungrowConfigEntry
) -> None:
    """Raise a repair when a capability test left registers changed.

    A snapshot outlives the run that took it precisely so that this can happen:
    it is written before the first write and removed only once everything in it
    is back. Finding one here means the last run did not get to the end of its
    restore, and the registers it names may still hold a test's values rather
    than the owner's.

    Deliberately not repaired automatically. `doc/architecture.md` states
    the rule -- the integration never writes a register during setup or reload,
    only on an explicit user action -- and a setup that silently wrote to an
    inverter would be a worse thing to have built than the problem it fixed.
    """
    from .capability_test import async_leftover, async_watch_stopped
    from .repairs import async_clear, async_raise

    snapshot = await async_leftover(hass, entry)
    if snapshot is None:
        async_clear(hass, entry)
        return
    _LOGGER.warning(
        "%s: a capability test did not finish putting things back. %d register(s) "
        "may still hold its values%s. See Settings -> Repairs.",
        entry.title,
        len(snapshot.narrowed().values),
        ", and the inverter may still be stopped"
        if snapshot.stopped_at is not None
        else "",
    )
    async_raise(hass, entry, snapshot)
    if snapshot.stopped_at is not None:
        async_watch_stopped(hass, entry, polled=True)


def _capacity(inverter: SungrowInverter) -> float | None:
    """Return register 5639's capacity in kWh, or None where it did not read."""
    try:
        value = inverter.field("battery_capacity_high_precision")
    except (AttributeError, KeyError):
        return None
    return None if value is None else float(value)


@callback
def _corrections_wanted(hass: HomeAssistant, entry: SungrowConfigEntry) -> bool:
    """Whether the owner's options name anything the load is corrected for."""
    answers = [entry.options]
    if entry.unique_id and (site := cluster.site_of(hass, entry.unique_id)) is not None:
        # The Site has the channel's answer, where there is one.
        answers.append(site.options)
    return bool(entry.options.get(CONF_EXTERNAL_SOURCES)) or any(
        options.get(CONF_METER_CHANNEL_2) == CHANNEL_2_GENERATOR for options in answers
    )


def _async_drop_unused_corrections(
    hass: HomeAssistant, entry: SungrowConfigEntry, serial: str
) -> None:
    """Delete the registry entries of corrections this house no longer wants.

    The one place this integration removes an entity, and the exception is
    principled. Everywhere else an absent entity means absent *hardware*,
    which can come back -- a third tracker at sunrise, a dongle that starts
    forwarding a block -- so nothing is ever removed and capabilities only
    grow. These two are different: they exist because an owner named another
    inverter, and they stop existing because the same owner unnamed it. There
    is no reading that could bring them back on its own.

    Left alone, Home Assistant restores the registry entry as `unavailable`
    forever, so a page that was turned off keeps a dead sensor on every
    dashboard card it reached. That is worse than untidy: `restored` entities
    look like a broken integration rather than a setting somebody changed.

    **Decided by the owner's options alone, never by a reading.** A generator
    on the meter's channel 2 is served only where that channel answered
    (`_with_owned_channel_2`), and a restart that lost that one read must not
    delete what the owner asked for: the entities are not created this time,
    and their registry entries wait for the next setup.
    """
    registry = er.async_get(hass)
    runtime = entry.runtime_data
    wanted = _corrections_wanted(hass, entry)
    for description in EXTERNAL_SENSORS:
        if wanted and (runtime.serves(description) or not runtime.corrects):
            continue
        entity_id = registry.async_get_entity_id(
            Platform.SENSOR, DOMAIN, f"{serial}_{description.key}"
        )
        if entity_id is not None:
            _LOGGER.debug(
                "%s: removing %s, no longer corrected", entry.title, entity_id
            )
            registry.async_remove(entity_id)


async def async_remove_config_entry_device(
    hass: HomeAssistant, entry: SungrowConfigEntry, device_entry: dr.DeviceEntry
) -> bool:
    """Let an owner delete a sub-device this entry no longer finds.

    Never removed automatically: a pack, wallbox or EnergyBridge that did not
    answer at this setup may answer at the next, and its device carries the
    history. Only the owner knows it is gone for good. The inverter and every
    device this setup found refuse, because the next poll would recreate them.
    """
    runtime = getattr(entry, "runtime_data", None)
    if runtime is None:
        # Not loaded -- the device is offline and setup is retrying -- so this
        # setup has not said what it found; refuse rather than guess.
        return False
    if runtime.is_device_only:
        # An iHomeManager, Logger or microinverter entry has its own device,
        # and nothing else.
        _prefix, info = runtime.device
        return not device_entry.identifiers & _identifiers(info)
    infos = (
        [] if runtime.is_wallbox_only else [runtime.inverter_coordinator.device_info]
    )
    infos += [
        c.device_info
        for c in (runtime.battery, runtime.wallbox, runtime.energybridge)
        if c is not None
    ]
    in_use = set().union(*(_identifiers(info) for info in infos))
    return not device_entry.identifiers & in_use


def _identifiers(info: dr.DeviceInfo) -> set[tuple[str, str]]:
    """Return a device info's identifiers, read by attribute; none if unset.

    Unset is a sentinel that Home Assistant 2026.12 renamed (`UNDEFINED` to
    `Undefined`, the old name deprecated); a type check needs neither name.
    """
    return info.identifiers if isinstance(info.identifiers, set) else set()


async def async_remove_entry(hass: HomeAssistant, entry: SungrowConfigEntry) -> None:
    """Clean up what outlives the entry: the capability test's stores.

    Everything else this integration owns is either in the entry or in the
    registries, and Home Assistant removes those itself. The snapshot, the
    kept runs and the readings' checks are not: each is a `Store`, a file in
    `.storage/` keyed by entry id, and deleting the entry would otherwise
    leave them there for good.

    Worth being clear about what this does **not** mean. A snapshot present at
    this moment is a house still carrying a run's values, and removing the
    entry throws away the only record of which ones. There is nothing to be
    done about that from here -- the entry is already going -- but it is the
    reason `repairs.py` raises the issue at *setup*, where somebody can still
    act on it.
    """
    if entry.data.get(CONF_KIND) == KIND_SITE:
        cluster.async_site_removed(hass, entry)
        return
    _async_drop_issues(hass, entry)
    # The diagnosis state an unload keeps for the next setup: none follows.
    from .diagnosis import KEPT_STATES

    hass.data.get(KEPT_STATES, {}).pop(entry.entry_id, None)
    # Imported here rather than at module level, matching
    # `_async_check_capability_test` above: `check_pinned_library.py` reads this
    # module's `sungrow_modbus` imports, and `capability_test` pulls in the
    # library's own `capability_test`, which only a released wheel provides.
    from .capability_test import async_forget, async_ledger_clear, plausibility_store
    from .wallbox_capability_test import (
        async_ledger_clear as async_wallbox_ledger_clear,
        plausibility_store as wallbox_plausibility_store,
        snapshot_store as wallbox_snapshot_store,
    )

    await async_forget(hass, entry)
    from .id_changes import async_remove as async_id_changes_remove

    await async_id_changes_remove(hass, entry)
    await recording.RecordingRunner(
        hass, entry, recording.Source(kind="hybrid", devices=dict, read=None)
    ).async_remove()
    await async_ledger_clear(hass, entry)
    await plausibility_store(hass, entry).async_remove()
    await grid_day.store(hass, entry).async_remove()
    await async_wallbox_ledger_clear(hass, entry)
    from .documented_capability_test import async_clear as async_documented_clear

    await async_documented_clear(hass, entry)
    await interactive_diagnosis.store(hass, entry.entry_id).async_remove()
    await wallbox_plausibility_store(hass, entry).async_remove()
    await wallbox_snapshot_store(hass, entry).async_remove()
    if entry.unique_id and entry.data.get(CONF_KIND) is None:
        cluster.async_inverter_removed(hass, entry.unique_id)
    wallbox_address.async_forget(hass, entry)
    if entry.data.get(CONF_KIND) == KIND_WALLBOX and entry.unique_id:
        # The inverter entry that left this wallbox to it reads it again.
        for other in hass.config_entries.async_entries(DOMAIN):
            runtime = getattr(other, "runtime_data", None)
            if getattr(runtime, "wallbox_elsewhere", None) == entry.unique_id:
                hass.config_entries.async_schedule_reload(other.entry_id)


@callback
def _async_drop_issues(hass: HomeAssistant, entry: SungrowConfigEntry) -> None:
    """Take the entry's repairs down with it: every issue id ends in its id.

    Left up, one stands until Home Assistant restarts, offering to write to a
    device that is no longer there.
    """
    for domain, issue_id in list(ir.async_get(hass).issues):
        if domain == DOMAIN and issue_id.endswith(f"_{entry.entry_id}"):
            ir.async_delete_issue(hass, DOMAIN, issue_id)


async def async_unload_entry(hass: HomeAssistant, entry: SungrowConfigEntry) -> bool:
    """Unload a config entry.

    The shared connection closes itself once the last entry holding a unit on
    it unloads, so there is nothing to tear down here.
    """
    # Whatever was forwarded, and only that: unloading a platform that was
    # never set up is harmless, but the pair must match or the next reload
    # forwards onto entities that were left behind.
    return await hass.config_entries.async_unload_platforms(entry, platforms(entry))
