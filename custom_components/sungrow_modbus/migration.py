"""Taking over the entity ids the YAML package created.

`modbus_sungrow.yaml` produces `sensor.total_dc_power`. This integration,
being device-scoped as a modern integration should be, would produce
`sensor.sh10rt_total_pv_input_power`. Recorder history and every dashboard card are
keyed by the entity_id, so which of the two an entity claims decides whether
years of data and a user's whole dashboard survive the switch.

The mechanism is `async_get_or_create(..., suggested_object_id=...)`, which
the entity registry documents as **not** prefixed with the device name. The
entities are registered on the legacy ids *before* the platforms add them; the
platforms then find the entries already there and keep them. History simply
continues — there is no recorder API involved, nothing is copied and nothing is
deleted.

What this deliberately does **not** change is the entities themselves. They
keep `has_entity_name`, their translation keys, device and state classes and
diagnostic categories, exactly as in a core integration. Only the id is
inherited, so a migrated installation is not a second-class one that has to be
maintained differently forever.

Three traps, each of which silently produces a wrong result rather than an
error, and each asserted in `tests/test_migration.py`:

* an id is handed out only if it is free in the registry **and** in the state
  machine, so the YAML package has to be unloaded — otherwise the registry
  appends `_2` and says nothing;
* removing the package does **not** free its registry rows. A YAML platform
  entity has no config entry to be cleaned up with, so its registry entry
  outlives it as an orphan and goes on reserving the id. It has to be removed
  before the id can be claimed — see `_async_release`;
* a rename *into* an id the recorder already knows is refused with nothing but
  a log line, which is why the id is claimed at creation rather than renamed
  into afterwards.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Collection, Mapping
from dataclasses import dataclass, field
import logging
from types import MappingProxyType

import attr
from sqlalchemy.exc import SQLAlchemyError

from homeassistant.components.recorder import DOMAIN as RECORDER_DOMAIN
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import ATTR_RESTORED, Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import (
    area_registry as ar,
    device_registry as dr,
    entity_registry as er,
)
from homeassistant.util import slugify
from sungrow_modbus import Capability
from sungrow_modbus.document_privacy import stand_in

from .const import (
    CONF_ENTITY_IDS,
    CONF_LEGACY_SLOT,
    DOMAIN,
    ENTITY_IDS_MIGRATE,
    ENTITY_IDS_MOVE,
)
from .derived_descriptions import DERIVED_BINARY_SENSORS, DERIVED_SENSORS
from .entity import SungrowEntityDescription
from .former_yaml import FORMER_YAML, YamlEntity
from .history_descriptions import HISTORY_DESCRIPTIONS
from .number_descriptions import NUMBER_DESCRIPTIONS
from .select_descriptions import SELECT_DESCRIPTIONS
from .sensor_descriptions import SENSOR_DESCRIPTIONS
from .shipped_names import SHIPPED_NAMES
from .switch_descriptions import SWITCH_DESCRIPTIONS

_LOGGER = logging.getLogger(__name__)

#: Every entity the integration can create, with the platform it belongs to.
DESCRIPTIONS: tuple[tuple[str, SungrowEntityDescription], ...] = (
    *(
        (Platform.SENSOR.value, d)
        for d in (*SENSOR_DESCRIPTIONS, *DERIVED_SENSORS, *HISTORY_DESCRIPTIONS)
    ),
    *((Platform.BINARY_SENSOR.value, d) for d in DERIVED_BINARY_SENSORS),
    # A `number` reads the same register as a sensor but is a different
    # entity, with its own id and its own history. The YAML had both, so a
    # migration has to claim both.
    *((Platform.NUMBER.value, d) for d in NUMBER_DESCRIPTIONS),
    *((Platform.SWITCH.value, d) for d in SWITCH_DESCRIPTIONS),
    *((Platform.SELECT.value, d) for d in SELECT_DESCRIPTIONS),
)


#: The YAML package's own sensor holding the inverter's serial number.
#:
#: The key to a two-inverter migration, and the reason it needs no question.
#: Its **state** is that inverter's serial, so an entry can find which of the
#: YAML's numbered slots was its own device by comparing against a serial it
#: already knows -- rather than asking the owner to remember which physical
#: inverter they called `inv 2` when they set the package up, possibly years
#: ago, in a file they may since have deleted.
LEGACY_SERIAL_UNIQUE_ID = "sg_inverter_serial"

#: What *registered* that sensor, which is not the domain it lives in. The
#: YAML package reads the serial over Modbus, so the registry records the
#: platform as `modbus` while the entity is a `sensor`. Getting this wrong
#: costs nothing visible -- the lookup simply never matches, and a
#: multi-inverter house silently migrates as though it had one inverter.
LEGACY_SERIAL_PLATFORM = "modbus"
LEGACY_SERIAL_DOMAIN = "sensor"


def _yaml_serial(state: str) -> str:
    """Return the serial in the YAML serial sensor's state, as the library reads it.

    The sensor is `data_type: string` over ten registers, and core's modbus
    integration decodes all 20 bytes untrimmed: an 11-character serial arrives
    with nine trailing NULs (issue #811). Cut as `words_text` cuts the
    integration's own, so the two compare equal.
    """
    return state.lstrip("\x00").split("\x00", 1)[0]


#: The integration's description of that sensor, which gives its legacy id in
#: each slot -- where the recorder keeps the serial once the package is gone.
_SERIAL_DESCRIPTION = next(
    description
    for platform, description in DESCRIPTIONS
    if platform == LEGACY_SERIAL_DOMAIN
    and description.legacy_unique_id == LEGACY_SERIAL_UNIQUE_ID
)

#: The suffixes a YAML install can have used, in the order they are tried.
#:
#: `modbus_sungrow.yaml` carries none;
#: `modbus_sungrow_multiple_inverters_<n>.yaml` appends ` inv <n>` to every
#: name and `_inv_<n>` to every unique_id. Both shapes exist in the wild for a
#: first inverter: the generator makes an `_inv_1` file, so a two-inverter
#: house may be running either the plain file plus `_inv_2`, or `_inv_1` plus
#: `_inv_2`. Which is why this is a search rather than arithmetic on an index.
#: `modbus_sungrow_second_inverter_experimental.yaml`, which went with the
#: package's 2025 version, appends ` 2` and `_2` instead.
SECOND_INVERTER_FILE = "_2"
LEGACY_SUFFIXES: tuple[str, ...] = (
    "",
    "_inv_1",
    "_inv_2",
    "_inv_3",
    SECOND_INVERTER_FILE,
)


@callback
def async_legacy_suffix(hass: HomeAssistant, serial: str | None) -> str | None:
    """Return which of the YAML package's inverter slots holds this device.

    `""` for a single-inverter install, `"_inv_2"` for the second inverter of a
    multi-inverter one, and `None` when the question cannot be answered --
    which is not a failure and must not be treated as `""`. Claiming the first
    inverter's ids for the second inverter's entry would hand one device the
    other's years of history, silently, and there is no undoing that by
    guessing again.

    Answered by **evidence rather than by asking**: the YAML's serial sensor
    for each slot holds that inverter's own serial as its state, and this entry
    already knows which serial it is talking to. A match is proof; the absence
    of one is only ignorance.

    Unanswerable in two ordinary cases, both of which mean the YAML package is
    not running right now: the package has already been removed, or the sensor
    is unavailable because the inverter is. So a caller that gets `None` should
    fall back to what it has stored rather than re-deriving.
    """
    if not serial:
        return None
    registry = er.async_get(hass)
    for suffix in LEGACY_SUFFIXES:
        entity_id = registry.async_get_entity_id(
            LEGACY_SERIAL_DOMAIN,
            LEGACY_SERIAL_PLATFORM,
            f"{LEGACY_SERIAL_UNIQUE_ID}{suffix}",
        )
        if entity_id is None:
            continue
        state = hass.states.get(entity_id)
        if state is not None and _yaml_serial(state.state) == serial:
            _LOGGER.debug(
                "%s matches the YAML package's %s slot (%s)",
                stand_in(serial),
                suffix or "single-inverter",
                entity_id,
            )
            return suffix
    return None


#: The slots only a file for more than one inverter creates. One of them ever
#: existing here is what makes the unsuffixed slot a guess.
NUMBERED_SUFFIXES: tuple[str, ...] = tuple(s for s in LEGACY_SUFFIXES if s)


async def async_measured_slot(hass: HomeAssistant, serial: str | None) -> str | None:
    """Return the slot whose serial sensor has, or recorded, this serial."""
    if not serial:
        return None
    if (suffix := async_legacy_suffix(hass, serial)) is not None:
        return suffix
    return await _async_recorded_suffix(hass, serial)


@callback
def async_plain_slot_taken(hass: HomeAssistant, but: str | None = None) -> bool:
    """Whether an entry other than `but` has the unsuffixed slot's ids already."""
    return any(
        entry.entry_id != but
        and entry.data.get(CONF_ENTITY_IDS) in (ENTITY_IDS_MIGRATE, ENTITY_IDS_MOVE)
        and stored_legacy_slot(entry) == ""
        for entry in hass.config_entries.async_entries(DOMAIN)
    )


async def async_resolve_legacy_slot(
    hass: HomeAssistant, serial: str | None
) -> str | None:
    """Return this device's YAML slot from every piece of evidence there is.

    In order, and each a measurement rather than a guess:

    1. the serial sensor's **live** state, `async_legacy_suffix`;
    2. the serial sensor's **recorded** states, which outlive the package by
       the recorder's retention -- ten days unless the owner changed it;
    3. `""` when no numbered slot has ever existed on this instance, in the
       registry or in the recorder. A house that only ever ran the plain
       file had one inverter, so the unsuffixed slot is proven, not assumed.

    Anything else is `None`: a numbered slot existed and nothing ties this
    serial to one. The caller must then claim nothing, because the only
    alternative is handing this device another inverter's history.
    """
    if not serial:
        return None
    if (suffix := await async_measured_slot(hass, serial)) is not None:
        return suffix
    if await _async_numbered_slots_seen(hass):
        return None
    return ""


@callback
def stored_legacy_slot(entry: ConfigEntry) -> str | None:
    """Return the slot an entry claims legacy ids from, `None` for none.

    A key that is absent is the unsuffixed slot: an entry that predates the
    slot keeps claiming what it always claimed. A key that is present and
    `None` is a slot that could not be determined, and claims nothing.
    """
    if CONF_LEGACY_SLOT not in entry.data:
        return ""
    slot: str | None = entry.data[CONF_LEGACY_SLOT]
    return slot


def _serial_slots(hass: HomeAssistant, suffixes: Collection[str]) -> dict[str, str]:
    """Return `{id: slot}` for the ids each slot's serial sensor has, or had.

    The slugified YAML name covers an orphan somebody deleted, whose rows the
    recorder kept. The registry's id follows a rename and comes second, so it
    wins: one inverter's serial sensor that the registry numbered `_2` is not
    the second inverter's.
    """
    slots: dict[str, str] = {}
    for suffix in suffixes:
        named = legacy_entity_id(Platform.SENSOR.value, _SERIAL_DESCRIPTION, suffix)
        if named is not None:
            slots[named] = suffix
    registry = er.async_get(hass)
    for suffix in suffixes:
        current = registry.async_get_entity_id(
            LEGACY_SERIAL_DOMAIN,
            LEGACY_SERIAL_PLATFORM,
            f"{LEGACY_SERIAL_UNIQUE_ID}{suffix}",
        )
        if current is not None:
            slots[current] = suffix
    return slots


async def _async_recorded_suffix(hass: HomeAssistant, serial: str) -> str | None:
    """Return the one slot whose serial sensor ever recorded this serial.

    `None` when none did, when the recorder is not there to ask, and when
    two slots did: a serial recorded under both is no evidence for either.
    """
    if RECORDER_DOMAIN not in hass.config.components:
        return None
    second = await _async_second_inverter_file_ran(hass)
    by_id = _serial_slots(
        hass,
        [
            suffix
            for suffix in LEGACY_SUFFIXES
            if suffix != SECOND_INVERTER_FILE or second
        ],
    )

    from sqlalchemy import select

    from homeassistant.components.recorder import get_instance
    from homeassistant.components.recorder.db_schema import States, StatesMeta
    from homeassistant.components.recorder.util import session_scope

    def _query() -> set[str]:
        with session_scope(hass=hass, read_only=True) as session:
            # SQL narrows to states holding the serial; the NUL padding is
            # cut in Python, since equality in SQL never matches it.
            rows = session.execute(
                select(StatesMeta.entity_id, States.state)
                .join(States, States.metadata_id == StatesMeta.metadata_id)
                .where(StatesMeta.entity_id.in_(list(by_id)))
                .where(States.state.contains(serial, autoescape=True))
                .distinct()
            )
            return {
                entity_id
                for entity_id, state in rows
                if entity_id is not None
                and state is not None
                and _yaml_serial(state) == serial
            }

    try:
        found = await get_instance(hass).async_add_executor_job(_query)
    except (SQLAlchemyError, RuntimeError) as err:
        _LOGGER.debug("Could not ask the recorder for the YAML serial: %s", err)
        return None
    suffixes = {by_id[entity_id] for entity_id in found}
    if len(suffixes) != 1:
        return None
    suffix = suffixes.pop()
    _LOGGER.debug(
        "%s was recorded in the YAML package's %s slot",
        stand_in(serial),
        suffix or "single-inverter",
    )
    return suffix


async def _async_numbered_slots_seen(hass: HomeAssistant) -> bool:
    """Return whether a multi-inverter YAML file ever ran here, or may have.

    A recorder that does not answer is no proof that none did: reading it so
    would hand this inverter the unsuffixed slot, which may be another's.
    """
    if any(async_legacy_entities(hass, suffix) for suffix in NUMBERED_SUFFIXES):
        return True
    wanted = set().union(
        *(legacy_entity_ids(s) for s in NUMBERED_SUFFIXES if s != SECOND_INVERTER_FILE)
    )
    found = await _async_query_history(hass, wanted)
    if found is None or found:
        return True
    return await _async_second_inverter_file_ran(hass) is not False


async def _async_second_inverter_file_ran(hass: HomeAssistant) -> bool | None:
    """Whether the 2025 file for a second inverter ran, `None` for no answer.

    Its ids end in `_2`, and so does any id the registry numbered because two
    versions of the package gave one name: an id alone proves nothing. The
    unique ids do, as long as the registry has them. With those deleted it is
    how many: that file gave every id its twin, the registry a few.
    """
    if async_legacy_entities(hass, SECOND_INVERTER_FILE):
        return True
    plain = await _async_query_history(hass, legacy_entity_ids())
    twins = await _async_query_history(hass, legacy_entity_ids(SECOND_INVERTER_FILE))
    if plain is None or twins is None:
        return None
    return bool(twins) and len(twins) * 2 > len(plain)


def legacy_entity_id(
    platform: str, description: SungrowEntityDescription, suffix: str = ""
) -> str | None:
    """Return the entity_id the YAML package gave this entity, if it had one.

    Derived the same way Home Assistant derived it in the first place — by
    slugifying the name — rather than from a table, so the two cannot drift.

    `suffix` is a slot from `LEGACY_SUFFIXES`, and it is applied to the **name**
    rather than to the finished id, because that is where the generator applies
    it: `modbus_sungrow_multiple_inverters_2.yaml` renames `Total DC power` to
    `Total DC power inv 2`, and Home Assistant slugified *that*. Appending
    `_inv_2` to the id reaches the same answer here and would stop doing so the
    first time a name contained something slugify treats differently.
    """
    if description.legacy_name is None:
        return None
    return _slot_id(platform, description.legacy_name, suffix)


def _slot_id(platform: str, name: str, suffix: str) -> str:
    """Return the id a YAML name had in one slot: `_inv_2` was ` inv 2` in it."""
    return f"{platform}.{slugify(name + suffix.replace('_', ' '))}"


def all_legacy_ids(
    platform: str, description: SungrowEntityDescription, suffix: str = ""
) -> tuple[str, ...]:
    """Return every id the package gave this entity, today's first."""
    former = FORMER_YAML.get((platform, description.key))
    ids = (
        legacy_entity_id(platform, description, suffix),
        _slot_id(platform, former.name, suffix) if former else None,
    )
    return tuple(dict.fromkeys(i for i in ids if i is not None))


def legacy_entity_ids(suffix: str = "") -> frozenset[str]:
    """Return the entity_id each YAML entity had **if it was never renamed**.

    For telling ids apart only. Identification goes through
    `async_legacy_entities`, which asks the registry rather than assuming.
    """
    return frozenset(
        entity_id
        for platform, description in DESCRIPTIONS
        for entity_id in all_legacy_ids(platform, description, suffix)
    )


@callback
def async_legacy_entities(
    hass: HomeAssistant, suffix: str = ""
) -> dict[tuple[str, str], str]:
    """Return each description's YAML entity, as `{(platform, key): id now}`.

    Keyed by platform *and* key, because a setting has two descriptions with
    the same key: `sensor.battery_min_soc` read the register and
    `number.battery_min_soc` wrote it. Keyed by the key alone the second
    would overwrite the first, and the sensor would lose its id to a `_2`
    suffix while the number took the one it wanted.

    Looked up by `unique_id` and platform, never by entity_id. That matters
    twice.

    It is the only **correct** identification. Most legacy ids carry
    nothing Sungrow-specific — `sensor.battery_level`, `sensor.grid_frequency`,
    `binary_sensor.battery_charging` — so matching on the id alone would
    mistake a battery integration's entity for one of ours, and then delete
    its registry entry in order to take the id.

    And it follows **renames**. A user who renamed `sensor.total_pv_generation`
    took their history with them, because the recorder keys on the id. Asking
    what registered the entity finds where the history actually is, where
    slugifying the YAML's old name would claim an id nothing has written to
    for years.

    Where the package's current entity is not there, its 2025 one is looked for
    (`FORMER_YAML`). A house that ran both has both, and the current one is
    where the newer history is.
    """
    registry = er.async_get(hass)
    found: dict[tuple[str, str], str] = {}
    for platform, description in DESCRIPTIONS:
        known: list[YamlEntity] = []
        if (
            description.legacy_name
            and description.legacy_unique_id
            and description.legacy_platform
        ):
            known.append(
                YamlEntity(
                    description.legacy_platform,
                    description.legacy_unique_id,
                    description.legacy_name,
                )
            )
        if (former := FORMER_YAML.get((platform, description.key))) is not None:
            known.append(former)
        for yaml in known:
            entity_id = registry.async_get_entity_id(
                platform, yaml.platform, f"{yaml.unique_id}{suffix}"
            )
            if entity_id is not None:
                found[platform, description.key] = entity_id
                break
    return found


@callback
def async_legacy_ids_known(hass: HomeAssistant, suffix: str = "") -> set[str]:
    """Return the entity ids the YAML package's own entities hold right now.

    Evidence that it is or was installed. `suffix` narrows that to one
    inverter's slot, so a second inverter is offered its *own* history rather
    than the first one's -- which is what it would be offered if this kept
    answering for the unsuffixed set.
    """
    return set(async_legacy_entities(hass, suffix).values())


@callback
def keys_for(entity_ids: set[str], suffix: str = "") -> dict[tuple[str, str], str]:
    """Return `{(platform, key): id}` for the un-renamed legacy ids given.

    The package's current id where both it and the 2025 one are here.
    """
    return {
        (platform, description.key): entity_id
        for platform, description in DESCRIPTIONS
        for entity_id in reversed(all_legacy_ids(platform, description, suffix))
        if entity_id in entity_ids
    }


async def async_legacy_ids_with_history(
    hass: HomeAssistant, suffix: str = ""
) -> set[str] | None:
    """Return legacy ids the recorder still holds rows for.

    The registry lookup is the good path, but it is not the only evidence that
    a YAML package was here. Its `doc/cleanup_entities.md` has told users for years
    to delete the orphaned entries a removed YAML platform leaves behind, and
    plenty have. Their registry is then clean while the recorder still holds
    years of rows under those ids — history that is perfectly migratable and
    that the registry can no longer point at.

    Without this the setup dialog would say nothing, hand out device-scoped
    ids, and strand the lot, with no way for the user to opt in afterwards.

    Falls back on the ids the YAML's names slugify to, since there is no
    registry entry left to ask. That cannot follow a rename — but a user who
    renamed an entity and then deleted its registry entry has already lost the
    thread themselves.

    Returns nothing when the recorder is not set up, which is legitimate: no
    recorder means no history to preserve. `None` where the recorder gave no
    answer.
    """
    return await _async_query_history(hass, legacy_entity_ids(suffix))


class RecorderSilentError(HomeAssistantError):
    """The recorder gave no answer about which ids hold history.

    Raised where going on would treat "no answer" as "no history": a plan
    made so renames into ids the recorder holds, which it refuses with a log
    line, and a claim made so strands the YAML package's history for good.
    """


@callback
def async_claim_needs_history(
    hass: HomeAssistant,
    entry: ConfigEntry,
    serial: str,
    capabilities: frozenset[Capability],
) -> bool:
    """Return whether a claim made now would depend on what the recorder holds.

    True while an entity this entry will create is not registered yet and the
    registry has no entry of the YAML package's for it: only the recorder can
    say whether its legacy id carries history. An installation whose entities
    are all registered is never claimed for again, so its setup does not wait
    on a recorder that will not answer. Which entities count is
    `async_claim_legacy_ids`'s own test (`_unclaimed`).
    """
    suffix = stored_legacy_slot(entry)
    if suffix is None:
        return False
    registry = er.async_get(hass)
    legacy = async_legacy_entities(hass, suffix)
    for platform, description in DESCRIPTIONS:
        if (platform, description.key) in legacy:
            continue
        if getattr(description, "legacy_only", False):
            # Takes its one id where it is free, with or without history.
            continue
        if legacy_entity_id(platform, description, suffix) is None:
            continue
        if _unclaimed(registry, entry, serial, capabilities, platform, description):
            return True
    return False


@callback
def _unclaimed(
    registry: er.EntityRegistry,
    entry: ConfigEntry,
    serial: str,
    capabilities: frozenset[Capability],
    platform: str,
    description: SungrowEntityDescription,
) -> bool:
    """Whether setup will create this entity and has not registered it yet.

    The same answer the platforms give: a 3P3L inverter's phase voltages and
    powers, a tier set to never, are never created. One registered already, by
    an earlier run of this entry, is never claimed again.
    """
    if description.requires is not None and description.requires not in capabilities:
        return False
    runtime = getattr(entry, "runtime_data", None)
    if runtime is not None and not runtime.serves(description):
        return False
    unique_id = f"{serial}_{description.key}"
    return registry.async_get_entity_id(platform, DOMAIN, unique_id) is None


async def _async_query_history(
    hass: HomeAssistant, wanted: Collection[str]
) -> set[str] | None:
    """Return which of `wanted` the recorder holds rows for, `None` for no answer.

    States or long-term statistics, because either outlives the other: the
    recorder forgets an id in `states_meta` once its last state is purged, ten
    days after the YAML package stopped unless the owner changed that, and keeps
    its statistics for good. A rename into an id that has only those is refused
    all the same.

    Without a recorder the answer is known, and is none of them.
    """
    if RECORDER_DOMAIN not in hass.config.components or not wanted:
        return set()

    from sqlalchemy import select

    from homeassistant.components.recorder import get_instance
    from homeassistant.components.recorder.db_schema import StatesMeta, StatisticsMeta
    from homeassistant.components.recorder.util import session_scope

    def _query() -> set[str]:
        with session_scope(hass=hass, read_only=True) as session:
            return {
                entity_id
                for column in (StatesMeta.entity_id, StatisticsMeta.statistic_id)
                for (entity_id,) in session.execute(
                    select(column).where(column.in_(list(wanted)))
                )
                if entity_id is not None
            }

    try:
        return await get_instance(hass).async_add_executor_job(_query)
    except (SQLAlchemyError, RuntimeError) as err:
        # A database that will not answer is not a reason to fail setup; it
        # only means this piece of evidence is unavailable.
        _LOGGER.debug("Could not ask the recorder about entity ids: %s", err)
        return None


@callback
def async_legacy_ids_live(hass: HomeAssistant, suffix: str = "") -> set[str]:
    """Return the legacy ids that still have a state.

    A live entity holds its id against the registry, so adopting one would
    produce `sensor.total_dc_power_2` instead — silently. This is the check
    that turns that into an error the user can act on: remove the YAML
    package and restart.
    """
    return {
        entity_id
        for entity_id in async_legacy_ids_known(hass, suffix)
        if _async_provided(hass, entity_id)
    }


@callback
def _async_provided(hass: HomeAssistant, entity_id: str) -> bool:
    """Return whether a running entity holds this id.

    Not merely whether it has a state: at every start Home Assistant writes
    an `unavailable` state flagged `restored` for each registry entry nothing
    provides, the YAML package's orphans included. That state is a
    placeholder, and removing the registry entry removes it with it.
    """
    state = hass.states.get(entity_id)
    return state is not None and not state.attributes.get(ATTR_RESTORED)


@callback
def async_claim_legacy_ids(
    hass: HomeAssistant,
    entry: ConfigEntry,
    serial: str,
    capabilities: frozenset[Capability],
    with_history: Mapping[tuple[str, str], str] = MappingProxyType({}),
) -> list[str]:
    """Register this integration's entities on the YAML package's ids.

    Runs before the platforms are forwarded, so the entries are already in
    place when the entities are added. Returns what was claimed, for the log.

    Only entities that will actually be created are claimed: pre-registering
    MPPT3 on a two-tracker inverter would leave a registry entry that nothing
    ever fills, which is the dead-entity problem this integration exists to
    avoid.

    Which **slot** of a multi-inverter YAML install this device was comes from
    the entry, written there when it was set up. It is not re-derived here, and
    that is the point: detection needs the YAML package to be running, and by
    the second setup it usually is not -- the user removed it, which is what
    the migration told them to do. Re-deriving would answer `None` then, and a
    `None` read as "no suffix" would point the second inverter at the first
    one's ids. So a slot stored as `None` -- one that could not be determined
    -- claims nothing at all.
    """
    suffix = stored_legacy_slot(entry)
    if suffix is None:
        return []
    registry = er.async_get(hass)
    claimed: list[str] = []
    legacy = async_legacy_entities(hass, suffix)

    for platform, description in DESCRIPTIONS:
        # Without a registry entry left, where the recorder still has the rows.
        legacy_id = legacy.get((platform, description.key)) or with_history.get(
            (platform, description.key)
        )
        if legacy_id is None and getattr(description, "legacy_only", False):
            # It is created for the YAML package's id alone, so without a trace
            # of the package left it still takes that one, if nobody has it.
            wanted = legacy_entity_id(platform, description, suffix)
            if wanted is not None and _async_free(hass, registry, wanted):
                legacy_id = wanted
        if legacy_id is None or not _unclaimed(
            registry, entry, serial, capabilities, platform, description
        ):
            continue

        unique_id = f"{serial}_{description.key}"
        yaml = registry.async_get(legacy_id)
        if not _async_release(hass, registry, legacy_id):
            continue

        created = registry.async_get_or_create(
            platform,
            DOMAIN,
            unique_id,
            suggested_object_id=legacy_id.split(".", 1)[1],
            config_entry=entry,
        )
        if created.entity_id != legacy_id and _async_free(hass, registry, legacy_id):
            # The registry brought back an entry this unique id had before:
            # an earlier entry for the same inverter, set up on device-scoped
            # ids and deleted, leaves its id in `deleted_entities`, and that id
            # wins over `suggested_object_id` (#798). The owner asked for the
            # YAML package's id this time, and it is free, so move the entry
            # there. Rows recorded under the device-scoped id stay where they
            # are; the recorder refuses to merge them into the legacy id's.
            created = registry.async_update_entity(
                created.entity_id, new_entity_id=legacy_id
            )
        if created.entity_id != legacy_id:
            # The id was taken after all. Leaving the entry behind would ship
            # the `_2` suffix this whole mechanism exists to avoid, so drop it
            # and let the platform assign a device-scoped id instead.
            _LOGGER.warning(
                "Could not take over %s; it is already in use. %s will get a "
                "device-scoped id instead",
                legacy_id,
                description.key,
            )
            registry.async_remove(created.entity_id)
            continue
        if _off_by_default(registry, legacy_id) and (
            yaml is None or yaml.disabled_by is None
        ):
            # Brought back disabled from that earlier entry, where it started
            # so by default; the YAML package's was on.
            registry.async_update_entity(legacy_id, disabled_by=None)
        claimed.append(legacy_id)

    return claimed


@callback
def _async_free(
    hass: HomeAssistant, registry: er.EntityRegistry, entity_id: str
) -> bool:
    """Whether nothing holds `entity_id`: no registry entry and no live state."""
    return not registry.async_is_registered(entity_id) and not _async_provided(
        hass, entity_id
    )


@callback
def _async_release(
    hass: HomeAssistant, registry: er.EntityRegistry, legacy_id: str
) -> bool:
    """Free a legacy id from the registry. False if it cannot be freed.

    Removing `modbus_sungrow.yaml` does not remove its entity registry
    entries. A YAML platform entity belongs to no config entry, so nothing
    ever cleans its row up: it stays behind as an orphan, shows in the UI as
    unavailable, and — the part that matters here — goes on reserving the
    entity_id. Claiming the id means removing that row first.

    **This does not touch any history.** The recorder keys its rows by
    entity_id through `states_meta`, which knows nothing about the registry,
    so the row is exactly what the new entity then writes into. That is also
    why the reverse migration works: nothing was deleted, only re-pointed.

    Removal is refused while an entity still provides the id -- a restored
    placeholder state does not count -- because then the YAML package is
    still loaded and the user should be removing it properly rather
    than having it pulled out from under a running instance.
    """
    existing = registry.async_get(legacy_id)
    if existing is None:
        if not _async_provided(hass, legacy_id):
            return True
        # An entity without a unique id, a template sensor in YAML for one: the
        # registry knows nothing of it, and it holds the id all the same.
        _LOGGER.warning(
            "%s is provided by an entity that is not in the entity registry; "
            "it keeps the id",
            legacy_id,
        )
        return False
    if existing.platform == DOMAIN:
        # Ours already, from a previous setup of this entry.
        return True
    if existing.config_entry_id is not None:
        # A YAML package's entity belongs to no config entry, so this is another
        # integration's, disabled or not loaded just now.
        _LOGGER.warning(
            "%s belongs to the %s integration; it keeps the id",
            legacy_id,
            existing.platform,
        )
        return False
    if _async_provided(hass, legacy_id):
        _LOGGER.warning(
            "%s is still provided by the %s integration; remove the YAML "
            "package and restart before migrating",
            legacy_id,
            existing.platform,
        )
        return False
    _LOGGER.debug(
        "Releasing %s from the %s integration so it can be taken over",
        legacy_id,
        existing.platform,
    )
    registry.async_remove(legacy_id)
    return True


#: Appended to an id whose recorded rows have to make way. Rows are renamed,
#: never copied or deleted, so the old series stays queryable under this name
#: until its owner decides what to do with it.
ARCHIVE_SUFFIX = "_archive"


@dataclass
class IdSwitch:
    """What switching an entry between legacy and modern ids will do.

    Planned before anything is touched, so the dialog that asks can say what
    happens to each kind of entity, and the switch itself only carries out
    what was shown.
    """

    to_legacy: bool
    #: `{current id: target}` where the current series moves with the entity:
    #: a registry rename, which the recorder follows.
    renames: dict[str, str] = field(default_factory=dict)
    #: `{current id: target}` where the target already holds a series and
    #: that one continues -- the setup flow's "migrate", reached later. The
    #: current series stays under its current id.
    joins: dict[str, str] = field(default_factory=dict)
    #: `{occupant: archive id}`, rows that are moved aside first so that a
    #: rename into their id is not refused.
    archives: dict[str, str] = field(default_factory=dict)
    #: Entities that exist with legacy ids only, removed on the way to modern
    #: ones. Their history stays under the id it was recorded on.
    dropped: list[str] = field(default_factory=list)
    #: Entities with a YAML id that stay where they are: on an id the owner
    #: chose, or because something else holds the target.
    kept: list[str] = field(default_factory=list)
    #: Moving entities to enable: the YAML package's was, and ours is disabled
    #: only because the integration starts it so.
    enable: set[str] = field(default_factory=set)

    @property
    def moved(self) -> int:
        """Return how many entities change id."""
        return len(self.renames) + len(self.joins)


async def async_plan_id_switch(
    hass: HomeAssistant,
    entry: ConfigEntry,
    *,
    to_legacy: bool,
    suffix: str | None = None,
    only: Collection[str] | None = None,
) -> IdSwitch:
    """Work out what switching this entry's entity ids would do.

    Only entities still on an id the integration gave them are moved, by this
    release or an earlier one (`_given_prefixes`). One somebody renamed by hand
    stays where they put it, in either direction, because that id is a decision
    of theirs and not a style of ours, and the plan names it.

    **Towards legacy ids** it is the setup flow's "migrate" made later. Where
    the legacy id still has the YAML package's rows, those continue -- that
    is what a person choosing legacy ids is after -- and the weeks recorded
    under the modern id stay there. Where it has none, the modern series is
    renamed across, so nothing is left behind.

    **Towards modern ids** the series moves with the entity, by rename. A
    modern id that already holds rows -- left there by an earlier switch the
    other way -- is archived first, because the recorder refuses a rename
    into an id it knows and says so only in the log.

    `suffix` is the YAML slot, when the caller has just settled it; otherwise
    the one stored with the entry. `only` narrows it to these entity ids.
    """
    plan = IdSwitch(to_legacy=to_legacy)
    registry = er.async_get(hass)
    serial = entry.unique_id
    if suffix is None:
        # Towards legacy ids the caller has refused an undetermined slot
        # already; towards modern ids the unsuffixed set only decides which
        # entities count as on a legacy id, and an undetermined entry claimed
        # none.
        suffix = stored_legacy_slot(entry) or ""
    recorded: set[str] | None = set()
    if (
        to_legacy
        and (recorded := await async_legacy_ids_with_history(hass, suffix)) is None
    ):
        raise RecorderSilentError(
            "the recorder did not say which YAML package ids hold history"
        )
    legacy = keys_for(recorded or set(), suffix) | async_legacy_entities(hass, suffix)
    every_legacy_id = legacy_entity_ids(suffix)
    reserved: set[str] = set()
    targets: dict[str, str] = {}
    prefixes = _given_prefixes(hass, entry)

    for platform, description in DESCRIPTIONS:
        entity_id = registry.async_get_entity_id(
            platform, DOMAIN, f"{serial}_{description.key}"
        )
        if entity_id is None or (only is not None and entity_id not in only):
            continue
        registry_entry = registry.async_get(entity_id)
        if registry_entry is None:
            continue
        legacy_id = legacy.get((platform, description.key)) or legacy_entity_id(
            platform, description, suffix
        )
        claimed = f"{platform}.{registry_entry.suggested_object_id}"
        on_legacy = entity_id in (legacy_id, claimed) or _is_legacy_id(
            entity_id, platform, description, suffix, every_legacy_id
        )

        given = entity_id == _automatic_id(registry, registry_entry) or bool(
            _prefixes_of(entity_id, description.key) & prefixes
        )

        if to_legacy:
            if on_legacy or legacy_id is None:
                continue
            occupant = registry.async_get(legacy_id)
            if (
                not given
                # Ours, or another integration's: the package's has no entry.
                or (
                    occupant is not None
                    and (
                        occupant.platform == DOMAIN
                        or occupant.config_entry_id is not None
                    )
                )
                # Held by an entity the registry does not know.
                or (occupant is None and _async_provided(hass, legacy_id))
            ):
                plan.kept.append(entity_id)
                continue
            targets[entity_id] = legacy_id
        else:
            if getattr(description, "legacy_only", False):
                plan.dropped.append(entity_id)
                continue
            if not on_legacy:
                if legacy_id is not None and not given:
                    plan.kept.append(entity_id)
                continue
            if only is not None and registry_entry.object_id_base is None:
                # Just claimed, and not added by its platform yet: without a name
                # and a device its id would be made of the serial number. The
                # options switch moves such a one: an early release left it.
                continue
            modern = _automatic_id(registry, registry_entry, reserved)
            reserved.add(modern)
            targets[entity_id] = modern

    occupied = await _async_query_history(hass, targets.values())
    if occupied is None:
        raise RecorderSilentError(
            "the recorder did not say which of the new ids hold history"
        )
    for entity_id, target in targets.items():
        if target not in occupied:
            plan.renames[entity_id] = target
        elif to_legacy:
            plan.joins[entity_id] = target
        else:
            plan.renames[entity_id] = target
            plan.archives[target] = await _async_archive_id(hass, target)
        if to_legacy and _off_by_default(registry, entity_id):
            yaml = registry.async_get(target)
            # With its registry entry deleted, having recorded says it was on.
            if target in occupied if yaml is None else yaml.disabled_by is None:
                plan.enable.add(entity_id)
    return plan


def _is_legacy_id(
    entity_id: str,
    platform: str,
    description: SungrowEntityDescription,
    suffix: str,
    every_legacy_id: frozenset[str],
) -> bool:
    """Whether this is an id the YAML package gave this entity in this slot."""
    own = all_legacy_ids(platform, description, suffix)
    return entity_id in own or (
        entity_id not in every_legacy_id
        and any(_numbered(entity_id, legacy_id) for legacy_id in own[:1])
    )


@callback
def async_adopted_ids(
    hass: HomeAssistant, entry: ConfigEntry
) -> dict[tuple[str, str], str]:
    """Return `{(platform, key): id}` for the entities that keep a YAML id.

    For an entry that keeps the package's ids. The entity suggests its id when
    it is added (`entity.SungrowEntity`), and Home Assistant then answers that
    id wherever it offers automatic ones: naming a new device and giving it an
    area renames every entity to them (#834). Without the suggestion the
    adopted id is lost with the first name or area.

    The id it is on now, where that is the package's; else what the registry
    remembers from the claim, so an entity renamed since can be put back by
    Home Assistant's own "recreate entity ids".
    """
    if (suffix := stored_legacy_slot(entry)) is None:
        return {}
    registry = er.async_get(hass)
    every_legacy_id = legacy_entity_ids(suffix)
    adopted: dict[tuple[str, str], str] = {}
    for platform, description in DESCRIPTIONS:
        entity_id = registry.async_get_entity_id(
            platform, DOMAIN, f"{entry.unique_id}_{description.key}"
        )
        if (
            entity_id is None
            or (registry_entry := registry.async_get(entity_id)) is None
        ):
            continue
        if _is_legacy_id(entity_id, platform, description, suffix, every_legacy_id):
            adopted[platform, description.key] = entity_id
        elif registry_entry.suggested_object_id is not None:
            adopted[platform, description.key] = (
                f"{platform}.{registry_entry.suggested_object_id}"
            )
    return adopted


@callback
def async_renamed_off_legacy_ids(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Whether an entry that adopted the YAML package's ids lost them since.

    What naming the device leaves (#834). Told by the entities that exist for
    those ids alone (`legacy_only`): they are created on them, while any other
    entity may have had no YAML entity to take an id from. Ids the owner typed
    do not count, only what Home Assistant would give the entity now.
    """
    registry = er.async_get(hass)
    entities = automatic = 0
    for platform, description in DESCRIPTIONS:
        entity_id = registry.async_get_entity_id(
            platform, DOMAIN, f"{entry.unique_id}_{description.key}"
        )
        if (
            not getattr(description, "legacy_only", False)
            or entity_id is None
            or (registry_entry := registry.async_get(entity_id)) is None
        ):
            continue
        entities += 1
        automatic += entity_id == _automatic_id(registry, registry_entry)
    return automatic * 2 > entities


def _numbered(entity_id: str, legacy_id: str) -> bool:
    """Whether `entity_id` is `legacy_id` with the number the registry appends.

    Two versions of the YAML package could register one name, so the newer one
    ran as `sensor.total_consumed_energy_2` and was adopted there. What the claim
    asked for cannot tell: adding the entity rewrites `suggested_object_id`.
    """
    prefix, _, number = entity_id.rpartition("_")
    return prefix == legacy_id and number.isdecimal()


def _off_by_default(registry: er.EntityRegistry, entity_id: str) -> bool:
    """Whether an entity is disabled, and nobody but the integration did it."""
    entry = registry.async_get(entity_id)
    return (
        entry is not None and entry.disabled_by is er.RegistryEntryDisabler.INTEGRATION
    )


def _prefixes_of(entity_id: str, key: str) -> set[str]:
    """Return what stands before one of this entity's shipped names in its id.

    Empty where the id ends in none of them, so somebody typed it. A number the
    registry appended is not part of a name: two inverters of one model share
    their device name, and the second one's ids all end in `_2`.
    """
    platform, object_id = entity_id.split(".", 1)
    stem, _, number = object_id.rpartition("_")
    candidates = (object_id, stem) if number.isdecimal() else (object_id,)
    return {
        candidate.removesuffix(slug).removesuffix("_")
        for name in SHIPPED_NAMES.get((platform, key), ())
        for candidate in candidates
        if candidate == (slug := slugify(name)) or candidate.endswith(f"_{slug}")
    }


@callback
def _given_prefixes(hass: HomeAssistant, entry: ConfigEntry) -> set[str]:
    """Return what Home Assistant has put before this entry's entity names.

    An id keeps what it was built from: the entity's name, the device's, and
    the area's, each as it was when the entity was created or its id last
    recreated. The names are known (`SHIPPED_NAMES`). The device's two names
    and every area are tried. What neither has any more, a device since
    renamed or an area since deleted, shows in the ids themselves: what stands
    before the names of most entities was not typed one by one.
    """
    registry = er.async_get(hass)
    areas = [area.name for area in ar.async_get(hass).async_list_areas()]
    prefixes = {
        slugify(f"{area} {name}")
        for device in dr.async_entries_for_config_entry(
            dr.async_get(hass), entry.entry_id
        )
        for name in (device.name, device.name_by_user)
        if name
        for area in ("", *areas)
    }
    seen: Counter[str] = Counter()
    entities = 0
    for platform, description in DESCRIPTIONS:
        if description.legacy_name is None:
            continue
        entity_id = registry.async_get_entity_id(
            platform, DOMAIN, f"{entry.unique_id}_{description.key}"
        )
        if entity_id is not None:
            entities += 1
            seen.update(_prefixes_of(entity_id, description.key))
    return prefixes | {
        prefix for prefix, count in seen.items() if count > max(1, entities / 2)
    }


def _automatic_id(
    registry: er.EntityRegistry,
    registry_entry: er.RegistryEntry,
    reserved: set[str] | None = None,
) -> str:
    """Return the id Home Assistant gives this entity when nobody chose one.

    Without the suggested object id, which pins it to the legacy id, and
    without a display name the owner set, which Home Assistant would
    otherwise fold into the id -- renaming an entity's name leaves its id
    where it was, so a name is not an id somebody chose.

    An entity that suggested its id has no base for another one in the
    registry, and Home Assistant would fall back on its name in the system's
    language, so the English name is given here (`entity.EnglishEntityId`).
    Not to one no platform has added: without its device the name alone would
    be the package's id again.
    """
    base = registry_entry.object_id_base
    if base is None and registry_entry.device_id is not None:
        key = registry_entry.unique_id.split("_", 1)[1]
        names = SHIPPED_NAMES.get((registry_entry.domain, key))
        base = names[-1] if names else registry_entry.original_name
    return registry.async_regenerate_entity_id(
        attr.evolve(
            registry_entry, suggested_object_id=None, name=None, object_id_base=base
        ),
        reserved_entity_ids=reserved,
    )


async def _async_archive_id(hass: HomeAssistant, entity_id: str) -> str:
    """Return the first archive id for `entity_id` the recorder does not know."""
    candidates = [
        f"{entity_id}{ARCHIVE_SUFFIX}",
        *(f"{entity_id}{ARCHIVE_SUFFIX}_{n}" for n in range(2, 100)),
    ]
    taken = await _async_query_history(hass, candidates)
    if taken is None:
        raise RecorderSilentError(
            f"the recorder did not say which archive ids of {entity_id} are taken"
        )
    return next(c for c in candidates if c not in taken)


@callback
def async_switch_entity_ids(
    hass: HomeAssistant, entry: ConfigEntry, plan: IdSwitch
) -> None:
    """Carry out a planned switch. Nothing is copied and nothing is deleted.

    Run while the entry is loaded: a registry rename of a live entity is the
    same thing the entity settings dialog does, and the platform re-adds the
    entity under its new id. The entry's reload afterwards builds the rest.
    """
    registry = er.async_get(hass)

    if plan.archives and RECORDER_DOMAIN in hass.config.components:
        from homeassistant.components.recorder import get_instance
        from homeassistant.components.recorder.statistics import (
            async_update_statistics_metadata,
        )

        # Queued on the recorder ahead of the renames below, so each target is
        # free by the time the recorder is asked to move a series into it.
        for occupant, archive in plan.archives.items():
            _LOGGER.info("Archiving the history of %s as %s", occupant, archive)
            get_instance(hass).async_update_states_metadata(
                occupant, new_entity_id=archive
            )
            async_update_statistics_metadata(hass, occupant, new_statistic_id=archive)

    for entity_id in plan.dropped:
        registry.async_remove(entity_id)

    for entity_id in plan.enable:
        # Before the moves, so a disabled entity's entry carries it along.
        registry.async_update_entity(entity_id, disabled_by=None)

    for entity_id, target in plan.renames.items():
        if not _async_release(hass, registry, target):
            continue
        registry.async_update_entity(entity_id, new_entity_id=target)

    for entity_id, target in plan.joins.items():
        if not _async_release(hass, registry, target):
            continue
        _async_rejoin(hass, registry, entry, entity_id, target)

    _LOGGER.info(
        "%s moved %d entities to %s ids",
        entry.title,
        plan.moved,
        "legacy" if plan.to_legacy else "modern",
    )


@callback
def _async_rejoin(
    hass: HomeAssistant,
    registry: er.EntityRegistry,
    entry: ConfigEntry,
    entity_id: str,
    target: str,
) -> None:
    """Put an entity on an id that has a history of its own, and continue it.

    A rename cannot do this: the recorder refuses to move a series into an id
    it already knows. So this is the setup flow's mechanism, claiming the id
    at creation: the registry entry is removed and created again on the
    target. The registry keeps a removed entry's settings -- name, area,
    labels, display options, disabled and hidden -- and hands them back when
    the same unique id is created again, so nothing the owner set is lost.

    It would also hand back the old **id**, if that is free in the state
    machine, which it is whenever the entity is disabled. The reservation
    keeps it taken for the moment the new entry is created. And a display
    name the owner set outranks the target when the id is generated, so it
    is set aside for that moment and put back after.
    """
    old = registry.async_get(entity_id)
    if old is None:
        return
    if old.name is not None:
        registry.async_update_entity(entity_id, name=None)
    registry.async_remove(entity_id)
    reserved = hass.states.async_available(entity_id)
    if reserved:
        hass.states.async_reserve(entity_id)
    try:
        created = registry.async_get_or_create(
            old.domain,
            DOMAIN,
            old.unique_id,
            suggested_object_id=target.split(".", 1)[1],
            config_entry=entry,
            device_id=old.device_id,
        )
    finally:
        if reserved:
            # Removing a state that was only reserved drops the reservation
            # and fires nothing.
            hass.states.async_remove(entity_id)
    if old.name is not None:
        registry.async_update_entity(created.entity_id, name=old.name)
    if created.entity_id != target:
        _LOGGER.warning(
            "Could not move %s to %s, which is in use; it is %s now",
            entity_id,
            target,
            created.entity_id,
        )
