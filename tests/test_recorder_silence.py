"""A recorder that gives no answer is not a recorder that holds no history.

`migration._async_query_history` returns `None` where the database would not
answer. Read as "no history", that detaches a YAML package user's years of
data without a word: an entity created on a device-scoped id is never claimed
later. So each place that asks says what it does with no answer: setup waits
while a claim depends on it, the setup question is still asked, and a switch
of ids is not planned.
"""

from __future__ import annotations

from types import SimpleNamespace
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
    CONF_UNIT_ID,
    DOMAIN,
    ENTITY_IDS_MIGRATE,
    ENTITY_IDS_NEW,
)
from custom_components.sungrow_modbus.flow_entity_ids import async_ask_entity_ids
from custom_components.sungrow_modbus.migration import (
    RecorderSilentError,
    async_plan_id_switch,
)
from homeassistant.components.recorder import Recorder
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component

from .conftest import SERIAL

LEGACY_ID = "sensor.total_pv_generation"
MODERN_ID = "sensor.sh10rt_total_pv_generation"
ENTRY_DATA = {CONF_HOST: "127.0.0.1", CONF_PORT: 5020, CONF_UNIT_ID: 1}

SILENT = "custom_components.sungrow_modbus.migration._async_query_history"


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


def _entry(hass: HomeAssistant, entity_ids: str) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={**ENTRY_DATA, CONF_ENTITY_IDS: entity_ids},
        unique_id=SERIAL,
        title="SH10RT",
    )
    entry.add_to_hass(hass)
    return entry


async def _yaml_history(hass: HomeAssistant) -> None:
    """Leave rows under the YAML package's id, as years of it do."""
    hass.states.async_set(LEGACY_ID, "1000.0")
    await hass.async_block_till_done()
    hass.states.async_remove(LEGACY_ID)
    await async_wait_recording_done(hass)


# -- setup ---------------------------------------------------------------------


async def test_a_first_setup_waits_for_the_recorder_s_answer(
    hass: HomeAssistant, recorder: None
) -> None:
    """Nothing is registered on a device-scoped id while the answer is missing."""
    await _yaml_history(hass)
    entry = _entry(hass, ENTITY_IDS_MIGRATE)

    with patch(SILENT, return_value=None):
        assert not await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.SETUP_RETRY
    registry = er.async_get(hass)
    assert not er.async_entries_for_config_entry(registry, entry.entry_id)

    # And with the answer, the id with the history is taken over.
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert registry.async_get(LEGACY_ID) is not None
    assert registry.async_get(MODERN_ID) is None


async def test_an_installation_already_claimed_does_not_wait(
    hass: HomeAssistant, recorder: None
) -> None:
    """A database hiccup at a restart costs an established house nothing."""
    await _yaml_history(hass)
    entry = _entry(hass, ENTITY_IDS_MIGRATE)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    with patch(SILENT, return_value=None):
        assert await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.LOADED


async def test_fresh_ids_never_wait(hass: HomeAssistant, recorder: None) -> None:
    """An entry that claims nothing has nothing to ask the recorder for."""
    entry = _entry(hass, ENTITY_IDS_NEW)

    with patch(SILENT, return_value=None):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.LOADED


# -- the setup question ---------------------------------------------------------


class _Flow(SimpleNamespace):
    """As much of a flow as the id question uses."""

    def async_show_form(self, **shown: Any) -> dict[str, Any]:
        return shown


async def _ask(hass: HomeAssistant, user_input: dict[str, Any] | None = None) -> Any:
    return await async_ask_entity_ids(
        _Flow(hass=hass),  # type: ignore[arg-type]
        step_id="entity_ids",
        slot="",
        name="SH10RT",
        user_input=user_input,
    )


async def test_the_question_is_asked_when_the_recorder_did_not_answer(
    hass: HomeAssistant, recorder: None
) -> None:
    """Not known to be none: the owner is told, and can still keep the ids."""
    with patch(SILENT, return_value=None):
        shown = await _ask(hass)
        chosen = await _ask(hass, {CONF_ENTITY_IDS: ENTITY_IDS_MIGRATE})

    assert shown["errors"] == {"base": "ids_history_unknown"}
    assert shown["description_placeholders"]["count"] == "?"
    assert "." in shown["description_placeholders"]["example"]
    assert chosen == ENTITY_IDS_MIGRATE


async def test_no_question_where_the_recorder_says_there_is_none(
    hass: HomeAssistant, recorder: None
) -> None:
    assert await _ask(hass) == ENTITY_IDS_NEW


# -- a switch of ids --------------------------------------------------------------


async def test_a_switch_is_not_planned_without_the_answer(
    hass: HomeAssistant, recorder: None
) -> None:
    entry = _entry(hass, ENTITY_IDS_NEW)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    with patch(SILENT, return_value=None):
        with pytest.raises(RecorderSilentError):
            await async_plan_id_switch(hass, entry, to_legacy=True, suffix="")
        with pytest.raises(RecorderSilentError):
            await async_plan_id_switch(hass, entry, to_legacy=False, suffix="")


async def test_the_options_flow_refuses_the_switch_and_changes_nothing(
    hass: HomeAssistant, recorder: None
) -> None:
    """Silent from the start, the slot cannot be told either: the page says so."""
    from .test_id_changes import _submission

    await _yaml_history(hass)
    entry = _entry(hass, ENTITY_IDS_NEW)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    result = await hass.config_entries.options.async_init(entry.entry_id)
    with patch(SILENT, return_value=None):
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], _submission(ENTITY_IDS_MIGRATE)
        )

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "legacy_slot_unknown"}
    assert entry.data[CONF_ENTITY_IDS] == ENTITY_IDS_NEW
    assert er.async_get(hass).async_get(MODERN_ID) is not None


async def test_the_options_flow_ends_where_the_plan_got_no_answer(
    hass: HomeAssistant, recorder: None
) -> None:
    """Silent only once the slot is known: no plan, no page of counts, no change."""
    from .test_id_changes import _submission

    await _yaml_history(hass)
    entry = _entry(hass, ENTITY_IDS_NEW)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    result = await hass.config_entries.options.async_init(entry.entry_id)
    with patch(
        "custom_components.sungrow_modbus.options_flow_ids.async_plan_id_switch",
        side_effect=RecorderSilentError("no answer"),
    ):
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], _submission(ENTITY_IDS_MIGRATE)
        )

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "recorder_silent"
    assert entry.data[CONF_ENTITY_IDS] == ENTITY_IDS_NEW
    assert er.async_get(hass).async_get(MODERN_ID) is not None
