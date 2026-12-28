"""Telling the owner which entity ids changed, for the stores outside Home Assistant.

The recorder follows a renamed entity; InfluxDB and everything like it does
not. So both paths that change ids -- the options page's switch, and a fresh
setup beside the YAML package's history -- record old and new id, raise a
repair, and hand the list over in the diagnostics download, which the Influx
helper reads. Against a real recorder, because "has history" is the
recorder's answer.
"""

from __future__ import annotations

import json
from pathlib import Path
import sys
from typing import Any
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
    DOMAIN,
    ENTITY_IDS_MIGRATE,
    ENTITY_IDS_NEW,
    SECTION_ADVANCED,
    SECTION_CAPABILITY_TEST,
    SECTION_DIAGNOSIS,
    SECTION_EXTERNAL,
    SECTION_PERMISSIONS,
    SECTION_POLLING,
)
from custom_components.sungrow_modbus.diagnostics import (
    async_get_config_entry_diagnostics,
)
from custom_components.sungrow_modbus.id_changes import (
    WHY_FRESH,
    WHY_TO_LEGACY,
    _store,
    async_load,
    issue_id,
)
from custom_components.sungrow_modbus.repairs import async_create_fix_flow
from homeassistant.components.recorder import Recorder
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er, issue_registry as ir
from homeassistant.setup import async_setup_component

from .conftest import SERIAL

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "helpers"))
from influx_copy import Pair, pairs_from_download

from .flow_helpers import ENTRY_DATA

LEGACY_ID = "sensor.total_pv_generation"
MODERN_ID = "sensor.sh10rt_total_pv_generation"


@pytest.fixture
async def mock_recorder_before_hass(
    async_test_recorder: RecorderInstanceContextManager,
) -> None:
    """Start the recorder before hass, as recorder tests must."""


@pytest.fixture
async def recorder(hass: HomeAssistant, recorder_mock: Recorder) -> None:
    await async_setup_component(hass, "sensor", {})
    await async_recorder_block_till_done(hass)


@pytest.fixture(autouse=True)
def _unit(sungrow_unit: MockModbusUnit):
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit",
        return_value=sungrow_unit,
    ):
        yield


async def _setup(hass: HomeAssistant, entity_ids: str) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={**ENTRY_DATA, CONF_ENTITY_IDS: entity_ids},
        unique_id=SERIAL,
        title="SH10RT",
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def _yaml_history(hass: HomeAssistant) -> None:
    """Leave rows under the YAML package's id, as years of it do."""
    hass.states.async_set(LEGACY_ID, "1000.0")
    await hass.async_block_till_done()
    hass.states.async_remove(LEGACY_ID)
    await async_wait_recording_done(hass)


def _submission(entity_ids: str) -> dict[str, Any]:
    return {
        CONF_ENTITY_IDS: entity_ids,
        SECTION_POLLING: {"realtime": 5, "fast": 10, "medium": 60, "slowest": 600},
        SECTION_PERMISSIONS: {},
        SECTION_EXTERNAL: {},
        SECTION_ADVANCED: {},
        SECTION_DIAGNOSIS: {},
        SECTION_CAPABILITY_TEST: {},
    }


async def _switch(hass: HomeAssistant, entry: MockConfigEntry, entity_ids: str) -> None:
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], _submission(entity_ids)
    )
    await hass.config_entries.options.async_configure(result["flow_id"], {})
    await hass.async_block_till_done()
    await async_wait_recording_done(hass)


async def _changes(hass: HomeAssistant, entry: MockConfigEntry) -> list[dict]:
    report = await async_get_config_entry_diagnostics(hass, entry)
    return report["id_changes"]


def _issue(hass: HomeAssistant, entry: MockConfigEntry) -> ir.IssueEntry | None:
    return ir.async_get(hass).async_get_issue(DOMAIN, issue_id(entry))


async def test_a_fresh_setup_without_yaml_history_raises_nothing(
    hass: HomeAssistant, recorder: None
) -> None:
    entry = await _setup(hass, ENTITY_IDS_NEW)
    assert _issue(hass, entry) is None
    assert await _changes(hass, entry) == []


async def test_a_fresh_setup_beside_yaml_history_names_the_ids_left_behind(
    hass: HomeAssistant, recorder: None
) -> None:
    await _yaml_history(hass)
    entry = await _setup(hass, ENTITY_IDS_NEW)

    issue = _issue(hass, entry)
    assert issue is not None
    assert f"`{LEGACY_ID}` → `{MODERN_ID}`" in issue.translation_placeholders["ids"]
    pairs = {c["old"]: (c["new"], c["why"]) for c in await _changes(hass, entry)}
    assert pairs[LEGACY_ID] == (MODERN_ID, WHY_FRESH)

    # Looked for once: a reload records nothing twice.
    count = len(pairs)
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert len(await _changes(hass, entry)) == count


async def test_a_switch_records_what_moved(hass: HomeAssistant, recorder: None) -> None:
    entry = await _setup(hass, ENTITY_IDS_NEW)
    await async_wait_recording_done(hass)
    await _switch(hass, entry, ENTITY_IDS_MIGRATE)

    pairs = {c["old"]: (c["new"], c["why"]) for c in await _changes(hass, entry)}
    assert pairs[MODERN_ID] == (LEGACY_ID, WHY_TO_LEGACY)
    assert _issue(hass, entry) is not None


async def test_confirming_takes_the_repair_down_and_keeps_the_list(
    hass: HomeAssistant, recorder: None
) -> None:
    await _yaml_history(hass)
    entry = await _setup(hass, ENTITY_IDS_NEW)
    issue = _issue(hass, entry)
    assert issue is not None

    flow: Any = await async_create_fix_flow(
        hass, issue_id(entry), dict(issue.data or {})
    )
    flow.hass = hass
    form = await flow.async_step_init()
    assert form["type"] == FlowResultType.FORM
    assert LEGACY_ID in form["description_placeholders"]["ids"]
    result = await flow.async_step_confirm({})
    assert result["type"] == FlowResultType.CREATE_ENTRY

    assert _issue(hass, entry) is None
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert _issue(hass, entry) is None
    assert any(c["old"] == LEGACY_ID for c in await _changes(hass, entry))


def test_the_influx_helper_reads_the_download(tmp_path: Path) -> None:
    """Object ids, as the InfluxDB integration tags points; removals left out."""
    download = tmp_path / "download.json"
    download.write_text(
        json.dumps(
            {
                "data": {
                    "id_changes": [
                        {"old": LEGACY_ID, "new": MODERN_ID, "why": WHY_FRESH},
                        {"old": "sensor.x_raw", "new": "", "why": WHY_TO_LEGACY},
                    ]
                }
            }
        ),
        encoding="utf-8",
    )
    assert pairs_from_download(download) == [
        Pair(WHY_FRESH, "sensor", "total_pv_generation", "sh10rt_total_pv_generation")
    ]


async def test_a_recorder_without_an_answer_is_asked_again(
    hass: HomeAssistant, recorder: None
) -> None:
    """Looked for once, but only an answer counts as having looked."""
    await _yaml_history(hass)
    with patch(
        "custom_components.sungrow_modbus.id_changes.async_legacy_ids_with_history",
        return_value=None,
    ):
        entry = await _setup(hass, ENTITY_IDS_NEW)
    assert _issue(hass, entry) is None

    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert _issue(hass, entry) is not None


async def test_the_list_follows_a_later_rename(
    hass: HomeAssistant, recorder: None, entity_registry: er.EntityRegistry
) -> None:
    """Home Assistant's screen for a new device renames every entity after it."""
    await _yaml_history(hass)
    entry = await _setup(hass, ENTITY_IDS_NEW)
    renamed = "sensor.technik_sh10rt_total_pv_generation"
    entity_registry.async_update_entity(MODERN_ID, new_entity_id=renamed)
    await hass.async_block_till_done()

    pairs = {c["old"]: c["new"] for c in await _changes(hass, entry)}
    assert pairs[LEGACY_ID] == renamed


async def test_a_list_from_before_the_keys_is_completed(
    hass: HomeAssistant, recorder: None, entity_registry: er.EntityRegistry
) -> None:
    await _yaml_history(hass)
    entry = await _setup(hass, ENTITY_IDS_NEW)
    data = await async_load(hass, entry)
    for change in data["changes"]:
        del change["key"]
    await _store(hass, entry).async_save(data)
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()

    entity_registry.async_update_entity(MODERN_ID, new_entity_id="sensor.pv")
    await hass.async_block_till_done()
    pairs = {c["old"]: c["new"] for c in await _changes(hass, entry)}
    assert pairs[LEGACY_ID] == "sensor.pv"


async def test_there_and_back_keeps_each_step(
    hass: HomeAssistant, recorder: None, entity_registry: er.EntityRegistry
) -> None:
    """Only an entity's last change follows; the earlier ones are what happened."""
    entry = await _setup(hass, ENTITY_IDS_NEW)
    await async_wait_recording_done(hass)
    await _switch(hass, entry, ENTITY_IDS_MIGRATE)
    await _switch(hass, entry, ENTITY_IDS_NEW)
    entity_registry.async_update_entity(MODERN_ID, new_entity_id="sensor.pv")

    steps = [
        (c["old"], c["new"])
        for c in await _changes(hass, entry)
        if c.get("key") == "total_pv_generation"
    ]
    assert steps == [(MODERN_ID, LEGACY_ID), (LEGACY_ID, "sensor.pv")]
