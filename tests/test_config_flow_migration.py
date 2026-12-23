"""The setup question: migrate the existing entities, or create new ones.

A user with years of `modbus_sungrow.yaml` history and a user installing this
for the first time need different things, and only the first has a decision to
make. So the question is asked when there is something to migrate and skipped
when there is not — a newcomer is never shown a choice about a package they
have never heard of.
"""

from __future__ import annotations

from unittest.mock import patch

from modbus_connection.mock import MockModbusUnit
import pytest
from pytest_homeassistant.components.recorder.common import (
    async_recorder_block_till_done,
)
from pytest_homeassistant.typing import RecorderInstanceContextManager

from custom_components.sungrow_modbus.const import (
    CONF_ENTITY_IDS,
    CONF_LEGACY_SLOT,
    CONF_UNIT_ID,
    DOMAIN,
    ENTITY_IDS_MIGRATE,
    ENTITY_IDS_MOVE,
    ENTITY_IDS_NEW,
)
from homeassistant.components.recorder import Recorder
from homeassistant.config_entries import SOURCE_USER
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component

from .conftest import SERIAL
from .test_entity_id_switch import _only_statistics

USER_INPUT = {CONF_HOST: "127.0.0.1", CONF_PORT: 5020, CONF_UNIT_ID: 1}

LEGACY_ID = "sensor.total_pv_generation"


@pytest.fixture
async def mock_recorder_before_hass(
    async_test_recorder: RecorderInstanceContextManager,
) -> None:
    """Start the recorder before hass, as recorder tests must."""


@pytest.fixture
async def recorder(hass: HomeAssistant, recorder_mock: Recorder) -> None:
    await async_setup_component(hass, "sensor", {})
    await async_recorder_block_till_done(hass)


@pytest.fixture
def probe(sungrow_unit: MockModbusUnit):
    """Answer the config flow's probe with the mock inverter."""

    class _Unit:
        async def __aenter__(self) -> MockModbusUnit:
            return sungrow_unit

        async def __aexit__(self, *args: object) -> None:
            return None

    # The entry that the flow creates is set up for real straight afterwards,
    # which would reach for the network. These tests are about the flow, so
    # setup is stubbed rather than mocked out device by device.
    with (
        patch(
            "custom_components.sungrow_modbus.config_flow_probes.async_get_temporary_unit",
            return_value=_Unit(),
        ),
        patch("custom_components.sungrow_modbus.async_setup_entry", return_value=True),
    ):
        yield


def _register_yaml_package(entity_registry: er.EntityRegistry) -> None:
    """Register the YAML package's entity the way the modbus platform does."""
    entity_registry.async_get_or_create(
        "sensor",
        "modbus",
        "sg_total_pv_generation",
        suggested_object_id="total_pv_generation",
    )


async def _connect(hass: HomeAssistant) -> dict:
    """Walk the flow through the menu and the manual connection step."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    # The flow opens by asking what the entry is for; these
    # tests are about the ordinary one.
    # The flow now opens on a menu: search the network, or say where it is.
    assert result["type"] is FlowResultType.MENU
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "manual"}
    )
    assert result["step_id"] == "manual"
    return await hass.config_entries.flow.async_configure(result["flow_id"], USER_INPUT)


async def test_a_newcomer_is_not_asked_about_migrating(
    hass: HomeAssistant, probe: None
) -> None:
    """No YAML package, no question, no mention of one."""
    result = await _connect(hass)

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_ENTITY_IDS] == ENTITY_IDS_NEW


async def test_the_last_screen_links_the_energy_dashboard_guide(
    hass: HomeAssistant, probe: None
) -> None:
    """The ordinary setup ends on the guide that says which sensors to pick.

    More than fifty energy sensors qualify for the Energy dashboard, and
    several have names that look right and are not.
    """
    import json
    from pathlib import Path

    import custom_components.sungrow_modbus as component
    from custom_components.sungrow_modbus.const import (
        DASHBOARD_GUIDE_URL,
        ENERGY_DASHBOARD_GUIDE_URL,
    )

    result = await _connect(hass)

    assert result["type"] is FlowResultType.CREATE_ENTRY
    # The key the frontend looks up as `config.create_entry.<description>`.
    assert result["description"] == "default"
    placeholders = result["description_placeholders"] or {}
    assert placeholders["energy_dashboard_url"] == ENERGY_DASHBOARD_GUIDE_URL
    assert placeholders["dashboard_url"] == DASHBOARD_GUIDE_URL
    assert DASHBOARD_GUIDE_URL.endswith("/doc/dashboard.md")
    assert ENERGY_DASHBOARD_GUIDE_URL.endswith("/doc/energy_dashboard.md")
    folder = Path(component.__file__).parent
    for name in ("strings.json", "translations/de.json"):
        texts = json.loads((folder / name).read_text(encoding="utf-8"))
        assert "{energy_dashboard_url}" in texts["config"]["create_entry"]["default"]
        assert "{dashboard_url}" in texts["config"]["create_entry"]["default"]


async def test_an_existing_user_is_asked(
    hass: HomeAssistant, probe: None, entity_registry: er.EntityRegistry
) -> None:
    """With entities to take over, the choice is put to the user."""
    _register_yaml_package(entity_registry)

    result = await _connect(hass)

    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "entity_ids"
    # The description says how many and gives one by name, so the user can see
    # what is actually at stake rather than a generic warning.
    assert result["description_placeholders"]["count"] == "1"
    assert result["description_placeholders"]["example"] == LEGACY_ID

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_ENTITY_IDS: ENTITY_IDS_MIGRATE}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_ENTITY_IDS] == ENTITY_IDS_MIGRATE
    assert result["data"][CONF_HOST] == USER_INPUT[CONF_HOST]
    assert result["context"]["unique_id"] == SERIAL


async def test_statistics_alone_are_history_to_migrate(
    hass: HomeAssistant,
    recorder: None,
    probe: None,
    entity_registry: er.EntityRegistry,
) -> None:
    """The package long gone and its registry entries deleted, as its guide said.

    Its states are purged by then and its years of statistics are not, so they
    are the only thing left that says it was here.
    """
    await _only_statistics(hass, LEGACY_ID, 1000.0)

    result = await _connect(hass)

    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "entity_ids"
    assert result["description_placeholders"]["example"] == LEGACY_ID


async def test_statistics_of_a_numbered_slot_leave_the_plain_one_unproven(
    hass: HomeAssistant, recorder: None, probe: None
) -> None:
    """A second inverter's statistics say that the unsuffixed ids may be its twin's."""
    await _only_statistics(hass, LEGACY_ID, 1000.0)
    await _only_statistics(hass, f"{LEGACY_ID}_inv_2", 2000.0)

    result = await _connect(hass)

    assert result["step_id"] == "slot_unknown"


async def test_choosing_new_entities_is_offered_the_same_way(
    hass: HomeAssistant, probe: None, entity_registry: er.EntityRegistry
) -> None:
    """The other answer is a real answer, not a fallback."""
    _register_yaml_package(entity_registry)

    result = await _connect(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_ENTITY_IDS: ENTITY_IDS_NEW}
    )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_ENTITY_IDS] == ENTITY_IDS_NEW


async def test_the_dialog_says_whether_the_package_is_still_running(
    hass: HomeAssistant, probe: None, entity_registry: er.EntityRegistry
) -> None:
    """Checked and stated, not warned about.

    The requirement was in the dialog text from the start and still caught
    people out: a sentence about what you ought to have done reads very
    differently from a line saying what is true right now. So the step looks,
    and reports what it found.
    """
    _register_yaml_package(entity_registry)

    result = await _connect(hass)
    # Nothing in the way, so no warning: the dialog's own text says both work.
    assert result["errors"] == {}
    # Filled in with the answer that leaves no history behind.
    assert result["data_schema"]({})[CONF_ENTITY_IDS] == ENTITY_IDS_MOVE
    (selector,) = result["data_schema"].schema.values()
    assert selector.config["options"] == [
        ENTITY_IDS_MOVE,
        ENTITY_IDS_MIGRATE,
        ENTITY_IDS_NEW,
    ]


async def test_a_running_package_is_reported_before_the_choice_is_made(
    hass: HomeAssistant, probe: None, entity_registry: er.EntityRegistry
) -> None:
    _register_yaml_package(entity_registry)
    hass.states.async_set(LEGACY_ID, "1234.5")

    result = await _connect(hass)

    # A translated error, shown before anything is chosen: a sentence handed
    # over as a placeholder would keep the system's language in a dialog that
    # follows the profile's (T-251 (Dialogs in one language)).
    assert result["errors"] == {"base": "legacy_package_still_loaded"}
    # Still filled in: submitting it says what to do first, where starting
    # fresh would leave the history behind at a click.
    assert result["data_schema"]({})[CONF_ENTITY_IDS] == ENTITY_IDS_MOVE


@pytest.mark.parametrize("choice", [ENTITY_IDS_MOVE, ENTITY_IDS_MIGRATE])
async def test_migrating_is_refused_while_the_yaml_package_is_loaded(
    hass: HomeAssistant,
    probe: None,
    entity_registry: er.EntityRegistry,
    choice: str,
) -> None:
    """The `_2` trap, turned into something the user can act on.

    A live legacy entity holds its id, so adoption would quietly produce
    `sensor.total_pv_generation_2` and orphan the history it was supposed to
    inherit. The flow says so instead, and stays on the step.
    """
    _register_yaml_package(entity_registry)
    hass.states.async_set(LEGACY_ID, "1234.5")

    result = await _connect(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_ENTITY_IDS: choice}
    )

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "legacy_package_still_loaded"}

    # Choosing new entities is still possible: nothing is being taken over,
    # so a loaded YAML package is not in the way.
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_ENTITY_IDS: ENTITY_IDS_NEW}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_an_undetermined_slot_is_explained_and_takes_no_legacy_ids(
    hass: HomeAssistant, probe: None, entity_registry: er.EntityRegistry
) -> None:
    """A numbered YAML slot existed, and nothing ties this inverter to one.

    The question is not put, because either answer to it could hand this
    inverter another one's history. The page says why and how to fix it, and
    the entry stores the slot as undetermined, which claims nothing.
    """
    for suffix in ("", "_inv_2"):
        entity_registry.async_get_or_create(
            "sensor",
            "modbus",
            f"sg_total_pv_generation{suffix}",
            suggested_object_id=f"total_pv_generation{suffix}",
        )

    result = await _connect(hass)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "slot_unknown"

    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_ENTITY_IDS] == ENTITY_IDS_NEW
    assert result["data"][CONF_LEGACY_SLOT] is None


async def test_a_single_inverter_package_is_still_offered(
    hass: HomeAssistant, probe: None, entity_registry: er.EntityRegistry
) -> None:
    """No numbered slot, so the unsuffixed one is proven and stored as such."""
    _register_yaml_package(entity_registry)

    result = await _connect(hass)
    assert result["step_id"] == "entity_ids"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_ENTITY_IDS: ENTITY_IDS_MIGRATE}
    )
    assert result["data"][CONF_LEGACY_SLOT] == ""
