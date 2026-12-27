"""The YAML package's ids, reached from the entry any release made.

An entity keeps the id it was created with, so an entry made by an early
preview is on ids built from names the integration has since changed.
`data/released_entity_ids.json` holds what each published release gave, read
by running that release's own code against the simulated inverter of these
tests, once with new ids and once on the YAML package's:
`[entity id, key, disabled, first release, last release]`.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from unittest.mock import patch

from modbus_connection.mock import MockModbusUnit
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus.const import (
    CONF_ENTITY_IDS,
    CONF_UNIT_ID,
    DOMAIN,
    ENTITY_IDS_MIGRATE,
    ENTITY_IDS_NEW,
)
from custom_components.sungrow_modbus.migration import (
    DESCRIPTIONS,
    _prefixes_of,
    async_plan_id_switch,
    async_switch_entity_ids,
    legacy_entity_id,
)
from custom_components.sungrow_modbus.shipped_names import SHIPPED_NAMES
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.helpers import (
    area_registry as ar,
    device_registry as dr,
    entity_registry as er,
)

from .conftest import SERIAL

RELEASED: dict[str, Any] = json.loads(
    (Path(__file__).parent / "data" / "released_entity_ids.json").read_text(
        encoding="utf-8"
    )
)
RELEASES = list(RELEASED["releases"])
YAML_IDS = {
    (platform, description.key): entity_id
    for platform, description in DESCRIPTIONS
    if (entity_id := legacy_entity_id(platform, description)) is not None
}
OFF = er.RegistryEntryDisabler.INTEGRATION
POWER_FLOW = ("sensor", "power_flow_status")


def _of(style: str, release: str) -> list[tuple[str, str, bool]]:
    """Return the entities one release made, as `(entity id, key, disabled)`."""
    at = RELEASES.index(release)
    return [
        (entity_id, key, disabled)
        for entity_id, key, disabled, first, last in RELEASED[style]
        if RELEASES.index(first) <= at <= RELEASES.index(last)
    ]


def _distinct(style: str) -> list[str]:
    """Return the first release of each run that made the same entities.

    A new config entry version counts as a difference: loading it migrates.
    """
    found: list[str] = []
    before: object = None
    for release in RELEASES:
        state = (_of(style, release), RELEASED["releases"][release])
        if state != before:
            found.append(release)
        before = state
    return found


@pytest.fixture(autouse=True)
def _unit(sungrow_unit: MockModbusUnit):
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit",
        return_value=sungrow_unit,
    ):
        yield


async def _entry_of(hass: HomeAssistant, style: str, release: str) -> MockConfigEntry:
    """Load this version of the integration on the entry a release left behind."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            CONF_HOST: "127.0.0.1",
            CONF_PORT: 5020,
            CONF_UNIT_ID: 1,
            CONF_ENTITY_IDS: style,
        },
        unique_id=SERIAL,
        title="SH10RT",
        version=1,
        minor_version=RELEASED["releases"][release],
    )
    entry.add_to_hass(hass)
    registry = er.async_get(hass)
    for entity_id, key, disabled in _of(style, release):
        platform, object_id = entity_id.split(".", 1)
        created = registry.async_get_or_create(
            platform,
            DOMAIN,
            f"{SERIAL}_{key}",
            suggested_object_id=object_id,
            disabled_by=OFF if disabled else None,
            config_entry=entry,
        )
        assert created.entity_id == entity_id
        # The platform that added it left no suggested id in the registry.
        created = registry.async_get_or_create(
            platform, DOMAIN, f"{SERIAL}_{key}", suggested_object_id=None
        )
        assert created.entity_id == entity_id
        assert created.suggested_object_id is None
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    return entry


def _ids(hass: HomeAssistant) -> dict[tuple[str, str], str]:
    """Return where each entity with a YAML id is."""
    registry = er.async_get(hass)
    return {
        (platform, key): entity_id
        for platform, key in YAML_IDS
        if (
            entity_id := registry.async_get_entity_id(
                platform, DOMAIN, f"{SERIAL}_{key}"
            )
        )
    }


async def _switch(
    hass: HomeAssistant, entry: MockConfigEntry, *, to_legacy: bool
) -> list[str]:
    """Switch as the options page does; return what it would name as kept."""
    plan = await async_plan_id_switch(hass, entry, to_legacy=to_legacy, suffix="")
    async_switch_entity_ids(hass, entry, plan)
    hass.config_entries.async_update_entry(
        entry,
        data={
            **entry.data,
            CONF_ENTITY_IDS: ENTITY_IDS_MIGRATE if to_legacy else ENTITY_IDS_NEW,
        },
    )
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    return plan.kept


def _assert_on_yaml_ids(hass: HomeAssistant) -> None:
    ids = _ids(hass)
    assert len(ids) > 100
    assert ids == {key: YAML_IDS[key] for key in ids}


@pytest.mark.parametrize("release", _distinct(ENTITY_IDS_NEW))
async def test_every_release_s_new_ids_reach_the_yaml_ids(
    hass: HomeAssistant, release: str
) -> None:
    """None stays behind, and the way back and forth again is open too."""
    entry = await _entry_of(hass, ENTITY_IDS_NEW, release)

    assert await _switch(hass, entry, to_legacy=True) == []
    _assert_on_yaml_ids(hass)

    assert await _switch(hass, entry, to_legacy=False) == []
    assert not set(_ids(hass).values()) & set(YAML_IDS.values())
    assert await _switch(hass, entry, to_legacy=True) == []
    _assert_on_yaml_ids(hass)


@pytest.mark.parametrize("release", _distinct(ENTITY_IDS_MIGRATE))
async def test_every_release_s_migrated_entry_stays_on_the_yaml_ids(
    hass: HomeAssistant, release: str
) -> None:
    """One already migrated is left alone by the update, and can switch."""
    entry = await _entry_of(hass, ENTITY_IDS_MIGRATE, release)
    before = {
        (entity_id.split(".")[0], key): entity_id
        for entity_id, key, _ in _of(ENTITY_IDS_MIGRATE, release)
        if (entity_id.split(".")[0], key) in YAML_IDS
    }
    assert before.items() <= _ids(hass).items()
    assert before == {key: YAML_IDS[key] for key in before}

    assert await _switch(hass, entry, to_legacy=False) == []
    assert not set(_ids(hass).values()) & set(YAML_IDS.values())
    assert await _switch(hass, entry, to_legacy=True) == []
    _assert_on_yaml_ids(hass)


def _built_from_no_recorded_name() -> list[str]:
    """Return the released ids that end in none of their entity's recorded names."""
    return [
        entity_id
        for entity_id, key, *_ in RELEASED[ENTITY_IDS_NEW]
        if (entity_id.split(".")[0], key) in YAML_IDS
        and "sh10rt" not in _prefixes_of(entity_id, key)
    ]


def test_every_released_id_is_built_from_a_recorded_name() -> None:
    """The table the switch reads knows each name a release gave an id from.

    This is what holds `shipped_names.py` against a hand edit: its generator
    renders from the file itself, so `gen-check` passes a deleted name.
    """
    assert _built_from_no_recorded_name() == [], (
        "shipped_names.py lacks a name a release built these ids from; "
        "names are only ever added"
    )


def test_deleting_a_name_a_release_shipped_is_caught() -> None:
    """Every name but today's, of every entity renamed since: none can go.

    Only what the recorded releases made on the simulated inverter can be
    held so: a name of an entity they never created is not.
    """
    renamed = {
        entity: names for entity, names in SHIPPED_NAMES.items() if len(names) > 1
    }
    held = 0
    for entity, names in renamed.items():
        for name in names[:-1]:
            without = tuple(other for other in names if other != name)
            with patch.dict(SHIPPED_NAMES, {entity: without}):
                held += bool(_built_from_no_recorded_name())
    assert renamed, "no entity was ever renamed: nothing to hold"
    assert held, "no deleted name was noticed"


def test_the_names_shipped_now_are_recorded() -> None:
    """A rename next release then leaves today's name known."""
    english = json.loads(
        (
            Path(__file__).parents[1]
            / "custom_components"
            / "sungrow_modbus"
            / "translations"
            / "en.json"
        ).read_text(encoding="utf-8")
    )["entity"]
    for platform, key in YAML_IDS:
        assert english[platform][key]["name"] in SHIPPED_NAMES[platform, key]


OLD = "v0.1.0a2"
BATTERY = ("sensor", "total_battery_charge")


def _device(hass: HomeAssistant, entry: MockConfigEntry) -> dr.DeviceEntry:
    device = dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, SERIAL), entry.entry_id
    )
    assert device is not None
    return device


def _recreate_ids(hass: HomeAssistant, count: int | None = None) -> None:
    """Recreate entity ids, as the device page's button does."""
    registry = er.async_get(hass)
    for entity_id in list(_ids(hass).values())[:count]:
        new = registry.async_regenerate_entity_id(registry.async_get(entity_id))
        if new != entity_id:
            registry.async_update_entity(entity_id, new_entity_id=new)


@pytest.mark.parametrize("release", [OLD, RELEASES[-1]])
@pytest.mark.parametrize("change", ["area", "name", "both"])
async def test_a_device_moved_or_renamed_since_setup_still_switches(
    hass: HomeAssistant, release: str, change: str
) -> None:
    """The ids keep the name the device had when they were made."""
    entry = await _entry_of(hass, ENTITY_IDS_NEW, release)
    device = _device(hass, entry)
    if change in ("area", "both"):
        area = ar.async_get(hass).async_create("Keller Waschküche")
        dr.async_get(hass).async_update_device(device.id, area_id=area.id)
    if change in ("name", "both"):
        dr.async_get(hass).async_update_device(device.id, name_by_user="Inverter")

    assert await _switch(hass, entry, to_legacy=True) == []
    _assert_on_yaml_ids(hass)


async def test_ids_from_an_area_and_a_name_both_gone_still_switch(
    hass: HomeAssistant,
) -> None:
    """Nothing in Home Assistant holds the old prefix; most of the ids share it."""
    entry = await _entry_of(hass, ENTITY_IDS_NEW, RELEASES[-1])
    device = _device(hass, entry)
    areas = ar.async_get(hass)
    area = areas.async_create("Attic")
    dr.async_get(hass).async_update_device(
        device.id, area_id=area.id, name_by_user="Old"
    )
    _recreate_ids(hass)
    assert _ids(hass)[BATTERY] == "sensor.attic_old_total_battery_charge_energy"
    areas.async_delete(area.id)
    dr.async_get(hass).async_update_device(device.id, name_by_user=None)

    assert await _switch(hass, entry, to_legacy=True) == []
    _assert_on_yaml_ids(hass)


async def test_a_second_inverter_of_the_same_model_switches(
    hass: HomeAssistant,
) -> None:
    """The first one's entities hold the ids, so this one's all end in `_2`."""
    registry = er.async_get(hass)
    for entity_id, key, _ in _of(ENTITY_IDS_NEW, OLD):
        platform, object_id = entity_id.split(".", 1)
        registry.async_get_or_create(
            platform, DOMAIN, f"B987654321_{key}", suggested_object_id=object_id
        )
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            CONF_HOST: "127.0.0.1",
            CONF_PORT: 5020,
            CONF_UNIT_ID: 1,
            CONF_ENTITY_IDS: ENTITY_IDS_NEW,
        },
        unique_id=SERIAL,
        title="SH10RT",
    )
    entry.add_to_hass(hass)
    for entity_id, key, _ in _of(ENTITY_IDS_NEW, OLD):
        platform, object_id = entity_id.split(".", 1)
        created = registry.async_get_or_create(
            platform,
            DOMAIN,
            f"{SERIAL}_{key}",
            suggested_object_id=object_id,
            config_entry=entry,
        )
        assert created.entity_id == f"{entity_id}_2"
        registry.async_get_or_create(
            platform, DOMAIN, f"{SERIAL}_{key}", suggested_object_id=None
        )
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert await _switch(hass, entry, to_legacy=True) == []
    _assert_on_yaml_ids(hass)


@pytest.mark.parametrize(
    "chosen", ["sensor.my_battery", "sensor.garage_total_battery_charge"]
)
async def test_an_id_the_owner_typed_is_kept_and_named(
    hass: HomeAssistant, chosen: str
) -> None:
    """Also one that ends in a name the integration has used."""
    entry = await _entry_of(hass, ENTITY_IDS_NEW, OLD)
    er.async_get(hass).async_update_entity(_ids(hass)[BATTERY], new_entity_id=chosen)
    await hass.async_block_till_done()

    for to_legacy in (True, False):
        assert await _switch(hass, entry, to_legacy=to_legacy) == [chosen]
        assert _ids(hass)[BATTERY] == chosen


@pytest.mark.parametrize("key", [BATTERY, ("sensor", "battery_min_soc")])
async def test_another_integration_s_disabled_entity_keeps_its_id(
    hass: HomeAssistant, key: tuple[str, str]
) -> None:
    """It has no state, so only the registry says the id is taken.

    One of ours that is there before the switch, and a raw sensor that the
    switch brings.
    """
    other = MockConfigEntry(domain="shelly")
    other.add_to_hass(hass)
    registry = er.async_get(hass)
    theirs = registry.async_get_or_create(
        "sensor",
        "shelly",
        "theirs",
        suggested_object_id=YAML_IDS[key].split(".")[1],
        disabled_by=er.RegistryEntryDisabler.USER,
        config_entry=other,
    )
    assert theirs.entity_id == YAML_IDS[key]
    entry = await _entry_of(hass, ENTITY_IDS_NEW, OLD)
    before = _ids(hass).get(key)

    kept = await _switch(hass, entry, to_legacy=True)

    assert kept == ([before] if before else [])
    assert registry.async_get(YAML_IDS[key]).platform == "shelly"
    assert _ids(hass)[key].startswith("sensor.sh10rt_")


def _yaml_entity(hass: HomeAssistant, *, disabled: bool = False) -> None:
    """Leave the YAML package's power flow sensor behind in the registry."""
    er.async_get(hass).async_get_or_create(
        "sensor",
        "modbus",
        "uid_power_flow_status",
        suggested_object_id="power_flow_status",
        disabled_by=er.RegistryEntryDisabler.USER if disabled else None,
    )


@pytest.mark.parametrize("release", [OLD, RELEASES[-1]])
@pytest.mark.parametrize(
    ("ours", "yaml", "after"),
    [
        (OFF, "on", None),
        (OFF, "off", OFF),
        (OFF, "absent", OFF),
        (er.RegistryEntryDisabler.USER, "on", er.RegistryEntryDisabler.USER),
    ],
)
async def test_what_the_yaml_package_had_on_is_on_after_the_switch(
    hass: HomeAssistant,
    release: str,
    ours: er.RegistryEntryDisabler,
    yaml: str,
    after: er.RegistryEntryDisabler | None,
) -> None:
    """Off by the integration's default yields; off by its owner does not."""
    if yaml != "absent":
        _yaml_entity(hass, disabled=yaml == "off")
    entry = await _entry_of(hass, ENTITY_IDS_NEW, release)
    registry = er.async_get(hass)
    registry.async_update_entity(_ids(hass)[POWER_FLOW], disabled_by=ours)

    await _switch(hass, entry, to_legacy=True)

    assert _ids(hass)[POWER_FLOW] == YAML_IDS[POWER_FLOW]
    assert registry.async_get(YAML_IDS[POWER_FLOW]).disabled_by is after


@pytest.mark.parametrize("by_user", [False, True])
async def test_deleting_the_entry_and_migrating_turns_it_on_too(
    hass: HomeAssistant, by_user: bool
) -> None:
    """The registry brings the deleted entity back as it was, disabled."""
    _yaml_entity(hass)
    entry = await _entry_of(hass, ENTITY_IDS_NEW, RELEASES[-1])
    registry = er.async_get(hass)
    if by_user:
        registry.async_update_entity(
            _ids(hass)[POWER_FLOW], disabled_by=er.RegistryEntryDisabler.USER
        )
    assert await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()

    again = MockConfigEntry(
        domain=DOMAIN,
        data={**entry.data, CONF_ENTITY_IDS: ENTITY_IDS_MIGRATE},
        unique_id=SERIAL,
        title="SH10RT",
    )
    again.add_to_hass(hass)
    assert await hass.config_entries.async_setup(again.entry_id)
    await hass.async_block_till_done()

    assert _ids(hass)[POWER_FLOW] == YAML_IDS[POWER_FLOW]
    assert registry.async_get(YAML_IDS[POWER_FLOW]).disabled_by is (
        er.RegistryEntryDisabler.USER if by_user else None
    )
