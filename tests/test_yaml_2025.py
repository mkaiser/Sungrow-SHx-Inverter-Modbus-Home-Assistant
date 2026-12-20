"""Moving from the YAML package's 2025 file, with one inverter and with two.

`data/yaml_2025_entities.json` is what that file (branch `archive/2025-legacy`)
and its generated twin for a second inverter define:
`[domain, platform, unique id, name, the twin's name]`. The twin's unique ids
are these with `_2`.
"""

from __future__ import annotations

import json
from pathlib import Path
import re
from unittest.mock import patch

from modbus_connection.mock import MockModbusUnit
import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.components.recorder.common import (
    async_recorder_block_till_done,
    async_wait_recording_done,
)
from pytest_homeassistant.typing import RecorderInstanceContextManager

from custom_components.sungrow_modbus.const import (
    CONF_ENTITY_IDS,
    CONF_LEGACY_SLOT,
    CONF_UNIT_ID,
    DOMAIN,
    ENTITY_IDS_MIGRATE,
    ENTITY_IDS_NEW,
)
from custom_components.sungrow_modbus.former_yaml import FORMER_YAML
from custom_components.sungrow_modbus.migration import (
    DESCRIPTIONS,
    async_plan_id_switch,
    async_resolve_legacy_slot,
    async_switch_entity_ids,
    legacy_entity_id,
    legacy_entity_ids,
)
from homeassistant.components.recorder import Recorder
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.util import slugify

from .conftest import SERIAL

ROOT = Path(__file__).parents[1]
YAML_2025: list[list[str]] = json.loads(
    (Path(__file__).parent / "data" / "yaml_2025_entities.json").read_text(
        encoding="utf-8"
    )
)
IDS_2025 = {f"{domain}.{slugify(name)}" for domain, _, _, name, _ in YAML_2025}
#: Where each entity with a counterpart was: today's id, or its 2025 one.
WANTED = {
    (platform, d.key): entity_id
    for platform, d in DESCRIPTIONS
    for entity_id in (
        legacy_entity_id(platform, d),
        f"{platform}.{slugify(FORMER_YAML[platform, d.key].name)}"
        if (platform, d.key) in FORMER_YAML
        else None,
    )
    if entity_id in IDS_2025
}
#: Not serial-shaped, so it cannot be a real one.
SECOND = "second-inverter"
SERIAL_UID = "sg_inverter_serial"


@pytest.fixture
async def mock_recorder_before_hass(
    async_test_recorder: RecorderInstanceContextManager,
) -> None:
    """Start the recorder before hass, as recorder tests must."""


@pytest.fixture(autouse=True)
async def recorder(hass: HomeAssistant, recorder_mock: Recorder) -> None:
    await async_recorder_block_till_done(hass)


@pytest.fixture(autouse=True)
def _unit(sungrow_unit: MockModbusUnit):
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit",
        return_value=sungrow_unit,
    ):
        yield


async def _package_ran(
    hass: HomeAssistant, *, orphans: bool, second: bool = False
) -> None:
    """Leave what the 2025 package does: recorded ids, and maybe registry rows."""
    registry = er.async_get(hass)
    ids = []
    for twin in (False, True) if second else (False,):
        for domain, platform, unique_id, name, twin_name in YAML_2025:
            entity_id = registry.async_get_or_create(
                domain,
                platform,
                f"{unique_id}_2" if twin else unique_id,
                suggested_object_id=slugify(twin_name if twin else name),
            ).entity_id
            ids.append(entity_id)
            serial = SECOND if twin else SERIAL
            hass.states.async_set(entity_id, serial if unique_id == SERIAL_UID else "1")
    await async_wait_recording_done(hass)
    for entity_id in ids:
        hass.states.async_remove(entity_id)
        if not orphans:
            registry.async_remove(entity_id)
    await async_wait_recording_done(hass)


async def _setup(
    hass: HomeAssistant, style: str, slot: str | None = ""
) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            CONF_HOST: "127.0.0.1",
            CONF_PORT: 5020,
            CONF_UNIT_ID: 1,
            CONF_ENTITY_IDS: style,
            CONF_LEGACY_SLOT: slot,
        },
        unique_id=SERIAL,
        title="SH10RT",
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def _ids(hass: HomeAssistant) -> dict[tuple[str, str], str]:
    """Return where each entity that had a 2025 counterpart is."""
    registry = er.async_get(hass)
    return {
        (platform, key): entity_id
        for platform, key in WANTED
        if (
            entity_id := registry.async_get_entity_id(
                platform, DOMAIN, f"{SERIAL}_{key}"
            )
        )
    }


async def _switch(hass: HomeAssistant, entry: MockConfigEntry, style: str) -> list[str]:
    plan = await async_plan_id_switch(
        hass, entry, to_legacy=style == ENTITY_IDS_MIGRATE
    )
    async_switch_entity_ids(hass, entry, plan)
    hass.config_entries.async_update_entry(
        entry, data={**entry.data, CONF_ENTITY_IDS: style}
    )
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    await async_wait_recording_done(hass)
    return plan.kept


@pytest.mark.parametrize("orphans", [True, False], ids=["orphans", "deleted"])
async def test_one_inverter_continues_every_2025_id_it_has(
    hass: HomeAssistant, orphans: bool
) -> None:
    await _package_ran(hass, orphans=orphans)
    await _setup(hass, ENTITY_IDS_MIGRATE)

    ids = _ids(hass)
    assert {("sensor", "battery_min_soc"), ("sensor", "total_pv_generation")} <= set(
        ids
    )
    assert len(ids) > 95
    assert ids == {key: WANTED[key] for key in ids}


@pytest.mark.parametrize("orphans", [True, False], ids=["orphans", "deleted"])
async def test_starting_fresh_and_switching_later_reaches_them_too(
    hass: HomeAssistant, orphans: bool
) -> None:
    await _package_ran(hass, orphans=orphans)
    entry = await _setup(hass, ENTITY_IDS_NEW)

    assert await _switch(hass, entry, ENTITY_IDS_MIGRATE) == []
    ids = _ids(hass)
    assert ids == {key: WANTED[key] for key in ids}

    # And away again: an id of the 2025 file is not one the owner typed.
    assert await _switch(hass, entry, ENTITY_IDS_NEW) == []
    assert not set(_ids(hass).values()) & IDS_2025


async def test_the_current_file_s_id_wins_where_both_ran(hass: HomeAssistant) -> None:
    """An updated package left both; the newer history is the current one's."""
    await _package_ran(hass, orphans=True)
    current = er.async_get(hass).async_get_or_create(
        "sensor",
        "modbus",
        "uid_sg_battery_min_soc",
        suggested_object_id="battery_min_soc",
    )
    await _setup(hass, ENTITY_IDS_MIGRATE)

    assert _ids(hass)["sensor", "battery_min_soc"] == current.entity_id


@pytest.mark.parametrize("orphans", [True, False], ids=["orphans", "deleted"])
async def test_each_of_two_inverters_finds_its_own_file(
    hass: HomeAssistant, orphans: bool
) -> None:
    await _package_ran(hass, orphans=orphans, second=True)

    assert await async_resolve_legacy_slot(hass, SERIAL) == ""
    assert await async_resolve_legacy_slot(hass, SECOND) == "_2"
    assert await async_resolve_legacy_slot(hass, "a-stranger") is None


@pytest.mark.parametrize("orphans", [True, False], ids=["orphans", "deleted"])
async def test_the_second_inverter_continues_its_own_ids(
    hass: HomeAssistant, orphans: bool
) -> None:
    """And the first one's are left for it."""
    await _package_ran(hass, orphans=orphans, second=True)
    await _setup(hass, ENTITY_IDS_MIGRATE, "_2")

    ids = _ids(hass)
    # Deleted, its name is all that is left, and the generator put a comment
    # into this one's.
    ids.pop(("sensor", "battery_capacity_high_precision"), None)
    assert len(ids) > 95
    assert ids == {key: f"{WANTED[key]}_2" for key in ids}


@pytest.mark.parametrize("orphans", [True, False], ids=["orphans", "deleted"])
async def test_a_few_numbered_ids_are_not_a_second_inverter(
    hass: HomeAssistant, orphans: bool
) -> None:
    """One inverter, whose package's update made the registry number some ids.

    Its serial sensor among them, so the only serial on record is at an id the
    second inverter's file would have given.
    """
    await _package_ran(hass, orphans=orphans)
    registry = er.async_get(hass)
    for unique_id, name in (
        ("uid_new_serial", "sungrow_inverter_serial_2"),
        ("uid_new_total", "total_pv_generation_2"),
    ):
        entity_id = registry.async_get_or_create(
            "sensor", "template", unique_id, suggested_object_id=name
        ).entity_id
        assert entity_id == f"sensor.{name}"
        hass.states.async_set(entity_id, SERIAL)
        await async_wait_recording_done(hass)
        hass.states.async_remove(entity_id)
        if not orphans:
            registry.async_remove(entity_id)

    assert await async_resolve_legacy_slot(hass, SERIAL) == ""


def test_what_is_not_continued_is_in_the_guide() -> None:
    """Each entity of the 2025 file moves, or is listed with the reason."""
    guide = (ROOT / "doc" / "migration.md").read_text(encoding="utf-8")
    section = guide.split("## From the 2025 YAML file")[1].split("\n## ")[0]
    moved, stays = section.split("### What does not move")
    left = IDS_2025 - legacy_entity_ids()
    assert left == set(re.findall(r"`((?:sensor|binary_sensor)\.\w+)`", stays))
    for (platform, key), yaml in FORMER_YAML.items():
        if slugify(yaml.name) != key:
            assert f"`{platform}.{slugify(yaml.name)}`" in moved
