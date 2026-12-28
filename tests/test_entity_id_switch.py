"""Moving an entry between legacy and modern ids, after setup.

The setup flow asks once which ids the entities take. Until the options page
could ask again, changing the answer meant removing the entry and adding it
back -- history survived that, every setting on the page did not.

What the switch must get right is where each series ends up, so these run
against a real recorder: a rename carries the series, a rename into an id the
recorder already knows is refused (`test_recorder_migration.py`), and the
switch has to route around that rather than discover it in the log.
"""

from __future__ import annotations

from datetime import timedelta
from unittest.mock import patch

from freezegun import freeze_time
from modbus_connection.mock import MockModbusUnit
import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.components.recorder.common import (
    async_recorder_block_till_done,
    async_wait_recording_done,
    get_start_time,
)
from pytest_homeassistant.typing import RecorderInstanceContextManager
from sqlalchemy import select

from custom_components.sungrow_modbus.cluster import record
from custom_components.sungrow_modbus.const import (
    CONF_CLUSTER,
    CONF_ENTITY_IDS,
    CONF_KIND,
    CONF_LEGACY_SLOT,
    DOMAIN,
    ENTITY_IDS_MIGRATE,
    ENTITY_IDS_NEW,
    KIND_SITE,
    SECTION_ADVANCED,
    SECTION_CAPABILITY_TEST,
    SECTION_DIAGNOSIS,
    SECTION_EXTERNAL,
    SECTION_PERMISSIONS,
    SECTION_POLLING,
)
from custom_components.sungrow_modbus.migration import _numbered
from custom_components.sungrow_modbus.sensor_descriptions import SENSOR_DESCRIPTIONS
from homeassistant.components.recorder import Recorder, history
from homeassistant.components.recorder.db_schema import StatesMeta
from homeassistant.components.recorder.models import StatisticMeanType
from homeassistant.components.recorder.statistics import (
    async_import_statistics,
    statistics_during_period,
)
from homeassistant.components.recorder.util import session_scope
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import (
    area_registry as ar,
    device_registry as dr,
    entity_registry as er,
)
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util

from .conftest import SERIAL
from .flow_helpers import ENTRY_DATA

OTHER_SERIAL = "B987654321"
LEGACY_ID = "sensor.total_pv_generation"
MODERN_ID = "sensor.sh10rt_total_pv_generation"
UNIQUE_ID = f"{SERIAL}_total_pv_generation"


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
    """Every reload in these tests reaches the same mock inverter."""
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit",
        return_value=sungrow_unit,
    ):
        yield


async def _setup(
    hass: HomeAssistant, unit: MockModbusUnit, entity_ids: str
) -> MockConfigEntry:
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


def _yaml_package_was_here(entity_registry: er.EntityRegistry) -> None:
    """Leave the YAML package's registry row behind, as removing it does."""
    entity_registry.async_get_or_create(
        "sensor",
        "modbus",
        "sg_total_pv_generation",
        suggested_object_id="total_pv_generation",
    )


def _submission(entity_ids: str) -> dict:
    return {
        CONF_ENTITY_IDS: entity_ids,
        SECTION_POLLING: {"realtime": 5, "fast": 10, "medium": 60, "slowest": 600},
        SECTION_PERMISSIONS: {},
        SECTION_EXTERNAL: {},
        SECTION_ADVANCED: {},
        SECTION_DIAGNOSIS: {},
        SECTION_CAPABILITY_TEST: {},
    }


async def _ask(hass: HomeAssistant, entry: MockConfigEntry, entity_ids: str) -> dict:
    """Open the options page and change the id style; return the confirmation."""
    result = await hass.config_entries.options.async_init(entry.entry_id)
    return await hass.config_entries.options.async_configure(
        result["flow_id"], _submission(entity_ids)
    )


async def _switch(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    unit: MockModbusUnit,
    entity_ids: str,
) -> dict:
    """Change the id style and confirm it."""
    result = await _ask(hass, entry, entity_ids)
    result = await hass.config_entries.options.async_configure(result["flow_id"], {})
    await hass.async_block_till_done()
    await async_wait_recording_done(hass)
    return result


def _meta(hass: HomeAssistant) -> set[str]:
    with session_scope(hass=hass, read_only=True) as session:
        return {row.entity_id for row in session.execute(select(StatesMeta)).scalars()}


def _states(hass: HomeAssistant, start, entity_id: str) -> list[str]:
    return [
        state.state
        for state in history.get_significant_states(
            hass, start - timedelta.resolution, None, [entity_id]
        ).get(entity_id, [])
    ]


async def _import_statistics(
    hass: HomeAssistant, statistic_id: str, total: float
) -> None:
    """Give an id one hour of long-term statistics, twenty days ago."""
    start = dt_util.utcnow().replace(minute=0, second=0, microsecond=0)
    async_import_statistics(
        hass,
        {
            "source": "recorder",
            "statistic_id": statistic_id,
            "name": None,
            "unit_of_measurement": "kWh",
            "unit_class": "energy",
            "has_sum": True,
            "mean_type": StatisticMeanType.NONE,
        },
        [{"start": start - timedelta(days=20), "state": total, "sum": total}],
    )
    await async_wait_recording_done(hass)


async def _only_statistics(
    hass: HomeAssistant, statistic_id: str, total: float
) -> None:
    """Leave what outlives the purge: a long-term series, and no state."""
    await _import_statistics(hass, statistic_id, total)
    assert statistic_id not in _meta(hass)


def _sums(hass: HomeAssistant, statistic_id: str) -> list[float | None]:
    """Return a series' hourly sums."""
    rows = statistics_during_period(
        hass,
        dt_util.utcnow() - timedelta(days=30),
        None,
        {statistic_id},
        "hour",
        None,
        {"sum"},
    )
    return [row["sum"] for row in rows.get(statistic_id, [])]


def _where(registry: er.EntityRegistry) -> str | None:
    return registry.async_get_entity_id("sensor", DOMAIN, UNIQUE_ID)


async def test_the_page_offers_the_current_style(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    entry = await _setup(hass, sungrow_unit, ENTITY_IDS_NEW)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["data_schema"](_submission(ENTITY_IDS_NEW))[CONF_ENTITY_IDS] == (
        ENTITY_IDS_NEW
    )


async def test_leaving_it_alone_moves_nothing(
    hass: HomeAssistant,
    sungrow_unit: MockModbusUnit,
    entity_registry: er.EntityRegistry,
) -> None:
    entry = await _setup(hass, sungrow_unit, ENTITY_IDS_NEW)
    result = await _ask(hass, entry, ENTITY_IDS_NEW)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert _where(entity_registry) == MODERN_ID


async def test_modern_to_legacy_carries_the_series_when_the_id_is_unused(
    hass: HomeAssistant,
    recorder: None,
    sungrow_unit: MockModbusUnit,
    entity_registry: er.EntityRegistry,
) -> None:
    """No YAML history to continue, so the integration's own series moves."""
    entry = await _setup(hass, sungrow_unit, ENTITY_IDS_NEW)
    await async_wait_recording_done(hass)
    assert MODERN_ID in _meta(hass)

    confirm = await _ask(hass, entry, ENTITY_IDS_MIGRATE)
    assert confirm["step_id"] == "entity_ids_legacy"
    assert confirm["description_placeholders"]["renames"] != "0"

    await _switch(hass, entry, sungrow_unit, ENTITY_IDS_MIGRATE)

    assert entry.data[CONF_ENTITY_IDS] == ENTITY_IDS_MIGRATE
    assert _where(entity_registry) == LEGACY_ID
    assert hass.states.get(LEGACY_ID) is not None
    meta = _meta(hass)
    assert LEGACY_ID in meta
    assert MODERN_ID not in meta


async def test_modern_to_legacy_continues_the_yaml_history(
    hass: HomeAssistant,
    recorder: None,
    sungrow_unit: MockModbusUnit,
    entity_registry: er.EntityRegistry,
) -> None:
    """What somebody who chose "start fresh" and regrets it is after.

    The YAML package's years continue under its id; the weeks recorded under
    the modern id stay there rather than being merged, which the recorder
    cannot do.
    """
    start = get_start_time(dt_util.utcnow())
    sungrow_unit.input[13002] = [10030 & 0xFFFF, 10030 >> 16]
    with freeze_time(start) as freezer:
        for minute, reading in enumerate([1000.0, 1002.0]):
            freezer.move_to(start + timedelta(minutes=minute))
            hass.states.async_set(LEGACY_ID, str(reading))
            await hass.async_block_till_done()
        hass.states.async_remove(LEGACY_ID)
        await async_wait_recording_done(hass)

        freezer.move_to(start + timedelta(minutes=5))
        entry = await _setup(hass, sungrow_unit, ENTITY_IDS_NEW)
        await async_wait_recording_done(hass)
        entity_registry.async_update_entity(MODERN_ID, name="PV total")

        confirm = await _ask(hass, entry, ENTITY_IDS_MIGRATE)
        assert confirm["description_placeholders"]["joins"] != "0"
        freezer.move_to(start + timedelta(minutes=10))
        await _switch(hass, entry, sungrow_unit, ENTITY_IDS_MIGRATE)

    assert _where(entity_registry) == LEGACY_ID
    # The owner's own name came along with the entity.
    assert entity_registry.async_get(LEGACY_ID).name == "PV total"
    assert _states(hass, start, LEGACY_ID)[:2] == ["1000.0", "1002.0"]
    assert _states(hass, start, LEGACY_ID)[-1] == "1003.0"
    assert MODERN_ID in _meta(hass)


async def test_modern_to_legacy_continues_statistics_whose_states_are_purged(
    hass: HomeAssistant,
    recorder: None,
    sungrow_unit: MockModbusUnit,
    entity_registry: er.EntityRegistry,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """The YAML package gone longer than the recorder keeps states.

    Its statistics are history to continue. Planned as a rename, the page
    would promise to move the newer series and the recorder would refuse.
    """
    await _only_statistics(hass, LEGACY_ID, 1000.0)
    entry = await _setup(hass, sungrow_unit, ENTITY_IDS_NEW)
    await async_wait_recording_done(hass)

    confirm = await _ask(hass, entry, ENTITY_IDS_MIGRATE)
    assert confirm["description_placeholders"]["joins"] != "0"
    await _switch(hass, entry, sungrow_unit, ENTITY_IDS_MIGRATE)

    assert _where(entity_registry) == LEGACY_ID
    assert _sums(hass, LEGACY_ID) == [1000.0]
    # The newer series stays where it was recorded, as any join leaves it.
    assert MODERN_ID in _meta(hass)
    assert "Cannot rename statistic_id" not in caplog.text


async def test_modern_to_legacy_from_ids_with_an_area_in_them(
    hass: HomeAssistant,
    recorder: None,
    sungrow_unit: MockModbusUnit,
    entity_registry: er.EntityRegistry,
) -> None:
    """#798: a device in an area, its ids recreated with the area in front.

    That is what Home Assistant builds once the device has an area, and the
    switch to legacy ids still takes them -- they are the ids the integration
    gave, not ones the owner typed.
    """
    _yaml_package_was_here(entity_registry)
    entry = await _setup(hass, sungrow_unit, ENTITY_IDS_NEW)
    area = ar.async_get(hass).async_create("Keller Waschküche")
    devices = dr.async_get(hass)
    device = devices.async_get_device_by_identifier((DOMAIN, SERIAL), entry.entry_id)
    assert device is not None
    devices.async_update_device(device.id, area_id=area.id)
    current = _where(entity_registry)
    assert current is not None
    recreated = entity_registry.async_regenerate_entity_id(
        entity_registry.async_get(current)
    )
    entity_registry.async_update_entity(current, new_entity_id=recreated)
    assert (
        _where(entity_registry) == "sensor.keller_waschkuche_sh10rt_total_pv_generation"
    )

    await _switch(hass, entry, sungrow_unit, ENTITY_IDS_MIGRATE)

    assert _where(entity_registry) == LEGACY_ID


async def test_legacy_to_modern_moves_the_series_and_drops_the_raw_sensors(
    hass: HomeAssistant,
    recorder: None,
    sungrow_unit: MockModbusUnit,
    entity_registry: er.EntityRegistry,
) -> None:
    _yaml_package_was_here(entity_registry)
    entry = await _setup(hass, sungrow_unit, ENTITY_IDS_MIGRATE)
    await async_wait_recording_done(hass)
    assert _where(entity_registry) == LEGACY_ID
    raw = [
        entity_id
        for description in SENSOR_DESCRIPTIONS
        if description.legacy_only
        and (
            entity_id := entity_registry.async_get_entity_id(
                "sensor", DOMAIN, f"{SERIAL}_{description.key}"
            )
        )
    ]
    assert raw

    confirm = await _ask(hass, entry, ENTITY_IDS_NEW)
    assert confirm["step_id"] == "entity_ids_modern"
    await _switch(hass, entry, sungrow_unit, ENTITY_IDS_NEW)

    assert entry.data[CONF_ENTITY_IDS] == ENTITY_IDS_NEW
    assert _where(entity_registry) == MODERN_ID
    meta = _meta(hass)
    assert MODERN_ID in meta
    assert LEGACY_ID not in meta
    for entity_id in raw:
        assert entity_registry.async_get(entity_id) is None


async def test_an_occupied_modern_id_is_archived_not_merged(
    hass: HomeAssistant,
    recorder: None,
    sungrow_unit: MockModbusUnit,
    entity_registry: er.EntityRegistry,
) -> None:
    """Rows already under the modern id are moved aside, then the rename runs.

    Without the archive the recorder refuses the rename and the long series
    is left behind under the legacy id while the entity writes elsewhere.
    """
    start = get_start_time(dt_util.utcnow())
    with freeze_time(start) as freezer:
        hass.states.async_set(MODERN_ID, "7.0")
        await hass.async_block_till_done()
        hass.states.async_remove(MODERN_ID)
        await async_wait_recording_done(hass)

        freezer.move_to(start + timedelta(minutes=5))
        _yaml_package_was_here(entity_registry)
        entry = await _setup(hass, sungrow_unit, ENTITY_IDS_MIGRATE)
        await async_wait_recording_done(hass)

        confirm = await _ask(hass, entry, ENTITY_IDS_NEW)
        assert (
            f"`{MODERN_ID}_archive`"
            in confirm["description_placeholders"]["archives_examples"]
        )
        await _switch(hass, entry, sungrow_unit, ENTITY_IDS_NEW)

    assert _where(entity_registry) == MODERN_ID
    assert _states(hass, start, f"{MODERN_ID}_archive")[0] == "7.0"
    assert "7.0" not in _states(hass, start, MODERN_ID)
    assert LEGACY_ID not in _meta(hass)


async def test_statistics_alone_on_a_modern_id_are_archived_too(
    hass: HomeAssistant,
    recorder: None,
    sungrow_unit: MockModbusUnit,
    entity_registry: er.EntityRegistry,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Their states purged, they still stand in the way of the long series."""
    _yaml_package_was_here(entity_registry)
    entry = await _setup(hass, sungrow_unit, ENTITY_IDS_MIGRATE)
    await async_wait_recording_done(hass)
    await _import_statistics(hass, LEGACY_ID, 1000.0)
    await _only_statistics(hass, MODERN_ID, 7.0)

    await _switch(hass, entry, sungrow_unit, ENTITY_IDS_NEW)

    assert _where(entity_registry) == MODERN_ID
    assert _sums(hass, MODERN_ID) == [1000.0]
    assert _sums(hass, f"{MODERN_ID}_archive") == [7.0]
    assert _sums(hass, LEGACY_ID) == []
    assert "Cannot rename statistic_id" not in caplog.text


async def test_a_round_trip_returns_everything(
    hass: HomeAssistant,
    recorder: None,
    sungrow_unit: MockModbusUnit,
    entity_registry: er.EntityRegistry,
) -> None:
    _yaml_package_was_here(entity_registry)
    entry = await _setup(hass, sungrow_unit, ENTITY_IDS_MIGRATE)
    await _switch(hass, entry, sungrow_unit, ENTITY_IDS_NEW)
    await _switch(hass, entry, sungrow_unit, ENTITY_IDS_MIGRATE)

    assert _where(entity_registry) == LEGACY_ID
    meta = _meta(hass)
    assert LEGACY_ID in meta
    assert MODERN_ID not in meta
    assert f"{LEGACY_ID}_2" not in meta


async def test_an_adopted_id_with_a_number_moves_too(
    hass: HomeAssistant,
    recorder: None,
    sungrow_unit: MockModbusUnit,
    entity_registry: er.EntityRegistry,
) -> None:
    """The YAML package's own `_2`, adopted with its history, is not a choice.

    Two versions of the package registered one name, so Home Assistant numbered
    the newer one's id; the integration continued that one.
    """
    numbered = f"{LEGACY_ID}_2"
    entity_registry.async_get_or_create(
        "sensor",
        "template",
        "an_older_packages_unique_id",
        suggested_object_id="total_pv_generation",
    )
    _yaml_package_was_here(entity_registry)
    entry = await _setup(hass, sungrow_unit, ENTITY_IDS_MIGRATE)
    await async_wait_recording_done(hass)
    assert _where(entity_registry) == numbered

    await _switch(hass, entry, sungrow_unit, ENTITY_IDS_NEW)

    assert _where(entity_registry) == MODERN_ID
    meta = _meta(hass)
    assert MODERN_ID in meta
    assert numbered not in meta


@pytest.mark.parametrize(
    ("entity_id", "numbered"),
    [
        ("sensor.total_pv_generation_2", True),
        ("sensor.total_pv_generation_12", True),
        ("sensor.total_pv_generation", False),
        ("sensor.total_pv_generation_inv_2", False),
        ("sensor.total_pv_generation_battery_discharge", False),
        ("sensor.my_total_pv_generation_2", False),
    ],
)
def test_a_number_is_all_that_may_follow(entity_id: str, numbered: bool) -> None:
    assert _numbered(entity_id, LEGACY_ID) is numbered


async def test_an_id_the_owner_chose_is_left_alone(
    hass: HomeAssistant,
    recorder: None,
    sungrow_unit: MockModbusUnit,
    entity_registry: er.EntityRegistry,
) -> None:
    entry = await _setup(hass, sungrow_unit, ENTITY_IDS_NEW)
    entity_registry.async_update_entity(MODERN_ID, new_entity_id="sensor.my_pv")
    await hass.async_block_till_done()

    await _switch(hass, entry, sungrow_unit, ENTITY_IDS_MIGRATE)

    assert _where(entity_registry) == "sensor.my_pv"


async def test_a_running_yaml_package_refuses_the_move_to_legacy(
    hass: HomeAssistant,
    sungrow_unit: MockModbusUnit,
    entity_registry: er.EntityRegistry,
) -> None:
    """Its live entities hold the ids, so the move would hand out `_2`."""
    entity_registry.async_get_or_create(
        "sensor",
        "modbus",
        "sg_total_pv_generation",
        suggested_object_id="total_pv_generation",
    )
    hass.states.async_set(LEGACY_ID, "1000.0")
    entry = await _setup(hass, sungrow_unit, ENTITY_IDS_NEW)

    confirm = await _ask(hass, entry, ENTITY_IDS_MIGRATE)
    # Said before anything is pressed, as a translated error.
    assert confirm["errors"] == {"base": "legacy_package_still_loaded"}
    result = await hass.config_entries.options.async_configure(confirm["flow_id"], {})

    assert result["errors"] == {"base": "legacy_package_still_loaded"}
    assert entry.data[CONF_ENTITY_IDS] == ENTITY_IDS_NEW
    assert _where(entity_registry) == MODERN_ID


@pytest.mark.parametrize("recorded", [False, True])
async def test_an_id_somebody_elses_entity_holds_is_left_to_it(
    recorder: None,
    hass: HomeAssistant,
    sungrow_unit: MockModbusUnit,
    entity_registry: er.EntityRegistry,
    recorded: bool,
) -> None:
    """A template sensor without a unique id holds a legacy id unregistered.

    The registry knows nothing of it, so the id looked free: the rename into it
    raised in the middle of the switch, and where it had history the entity
    landed on the id with `_2`.
    """
    entry = await _setup(hass, sungrow_unit, ENTITY_IDS_NEW)
    hass.states.async_set(LEGACY_ID, "1234")
    if recorded:
        await async_wait_recording_done(hass)

    result = await _switch(hass, entry, sungrow_unit, ENTITY_IDS_MIGRATE)

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert _where(entity_registry) == MODERN_ID
    assert hass.states.get(LEGACY_ID).state == "1234"
    assert entity_registry.async_is_registered("sensor.load_power")


async def test_a_disabled_entity_lands_on_the_target_too(
    hass: HomeAssistant,
    recorder: None,
    sungrow_unit: MockModbusUnit,
    entity_registry: er.EntityRegistry,
) -> None:
    """A disabled entity's old id is free, and would be handed back.

    It has no state, so nothing holds the id in the state machine, and the
    registry gives a re-created entry its old id whenever it can. The join
    reserves it for that moment.
    """
    hass.states.async_set(LEGACY_ID, "1000.0")
    await hass.async_block_till_done()
    hass.states.async_remove(LEGACY_ID)
    await async_wait_recording_done(hass)

    entry = await _setup(hass, sungrow_unit, ENTITY_IDS_NEW)
    entity_registry.async_update_entity(
        MODERN_ID, disabled_by=er.RegistryEntryDisabler.USER
    )
    await hass.async_block_till_done()
    assert hass.states.get(MODERN_ID) is None

    await _switch(hass, entry, sungrow_unit, ENTITY_IDS_MIGRATE)

    assert _where(entity_registry) == LEGACY_ID
    assert entity_registry.async_get(LEGACY_ID).disabled_by is (
        er.RegistryEntryDisabler.USER
    )


async def test_an_undetermined_slot_refuses_the_move_to_legacy(
    hass: HomeAssistant,
    sungrow_unit: MockModbusUnit,
    entity_registry: er.EntityRegistry,
) -> None:
    """Refused on the options page itself, before anything is planned.

    A numbered YAML slot existed and this inverter's serial matches none, so
    the legacy ids could be another inverter's history.
    """
    for suffix in ("", "_inv_2"):
        entity_registry.async_get_or_create(
            "sensor",
            "modbus",
            f"sg_total_pv_generation{suffix}",
            suggested_object_id=f"total_pv_generation{suffix}",
        )
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={**ENTRY_DATA, CONF_ENTITY_IDS: ENTITY_IDS_NEW, CONF_LEGACY_SLOT: None},
        unique_id=SERIAL,
        title="SH10RT",
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    result = await _ask(hass, entry, ENTITY_IDS_MIGRATE)

    assert result["step_id"] == "init"
    assert result["errors"] == {"base": "legacy_slot_unknown"}
    assert entry.data[CONF_ENTITY_IDS] == ENTITY_IDS_NEW
    assert entry.data[CONF_LEGACY_SLOT] is None
    assert _where(entity_registry) == MODERN_ID


def _two_inverter_package_was_here(entity_registry: er.EntityRegistry) -> None:
    """Leave the rows of a two-inverter YAML install, with no serial to match."""
    for suffix in ("", "_inv_2"):
        entity_registry.async_get_or_create(
            "sensor",
            "modbus",
            f"sg_total_pv_generation{suffix}",
            suggested_object_id=f"total_pv_generation{suffix}",
        )


async def test_an_entry_from_before_the_slot_keeps_the_ids_it_holds(
    hass: HomeAssistant,
    recorder: None,
    sungrow_unit: MockModbusUnit,
    entity_registry: er.EntityRegistry,
) -> None:
    """On legacy ids with no slot stored, the unsuffixed slot is a fact.

    It is what the entry claimed. Measured instead, this house answers
    "unknown", and the way back would be refused for good.
    """
    _two_inverter_package_was_here(entity_registry)
    entry = await _setup(hass, sungrow_unit, ENTITY_IDS_MIGRATE)
    assert CONF_LEGACY_SLOT not in entry.data
    assert _where(entity_registry) == LEGACY_ID

    await _switch(hass, entry, sungrow_unit, ENTITY_IDS_NEW)
    assert _where(entity_registry) == MODERN_ID
    assert entry.data[CONF_LEGACY_SLOT] == ""

    await _switch(hass, entry, sungrow_unit, ENTITY_IDS_MIGRATE)
    assert _where(entity_registry) == LEGACY_ID


async def test_an_entry_that_never_claimed_is_measured_before_it_does(
    hass: HomeAssistant,
    sungrow_unit: MockModbusUnit,
    entity_registry: er.EntityRegistry,
) -> None:
    """No slot stored and modern ids: nothing says it was the first inverter.

    Reading it as the unsuffixed slot could hand it the other one's history.
    """
    _two_inverter_package_was_here(entity_registry)
    entry = await _setup(hass, sungrow_unit, ENTITY_IDS_NEW)
    assert CONF_LEGACY_SLOT not in entry.data

    result = await _ask(hass, entry, ENTITY_IDS_MIGRATE)

    assert result["errors"] == {"base": "legacy_slot_unknown"}
    assert _where(entity_registry) == MODERN_ID


async def _ask_on_a_site(
    hass: HomeAssistant, unit: MockModbusUnit, master: str, slave: str
) -> dict:
    """Ask for the legacy ids as one of a Site's two inverters.

    Their page has no section for other inverters: that list is the Site's.
    """
    MockConfigEntry(
        domain=DOMAIN,
        data={CONF_KIND: KIND_SITE},
        options={CONF_CLUSTER: record(master, [slave], [master, slave])},
        title="Site",
    ).add_to_hass(hass)
    entry = await _setup(hass, unit, ENTITY_IDS_NEW)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    submission = _submission(ENTITY_IDS_MIGRATE)
    del submission[SECTION_EXTERNAL]
    return await hass.config_entries.options.async_configure(
        result["flow_id"], submission
    )


@pytest.mark.parametrize(
    ("master", "slave", "errors"),
    [
        (OTHER_SERIAL, SERIAL, {"base": "legacy_slot_unknown"}),
        (SERIAL, OTHER_SERIAL, None),
    ],
    ids=["slave", "master"],
)
async def test_a_slave_is_not_offered_its_master_s_history(
    hass: HomeAssistant,
    sungrow_unit: MockModbusUnit,
    entity_registry: er.EntityRegistry,
    master: str,
    slave: str,
    errors: dict[str, str] | None,
) -> None:
    """One set of old ids in a cluster, and the master has not taken it.

    Nothing recorded whose they were, so the unsuffixed slot is only what is
    left over. They are the master's to take, as in setup, never the slave's.
    """
    _yaml_package_was_here(entity_registry)
    result = await _ask_on_a_site(hass, sungrow_unit, master, slave)

    assert result["step_id"] == ("init" if errors else "entity_ids_legacy")
    assert (result["errors"] or None) == errors
    assert _where(entity_registry) == MODERN_ID


async def test_a_slave_whose_serial_the_package_recorded_is_offered_its_own(
    hass: HomeAssistant,
    sungrow_unit: MockModbusUnit,
    entity_registry: er.EntityRegistry,
) -> None:
    """Measured beats the role: the package ran for this inverter alone."""
    _yaml_package_was_here(entity_registry)
    serial = entity_registry.async_get_or_create(
        "sensor", "modbus", "sg_inverter_serial"
    )
    hass.states.async_set(serial.entity_id, SERIAL)
    result = await _ask_on_a_site(hass, sungrow_unit, OTHER_SERIAL, SERIAL)

    assert result["step_id"] == "entity_ids_legacy"


async def test_a_confirmed_move_stores_the_slot_its_plan_was_made_for(
    hass: HomeAssistant,
    recorder: None,
    sungrow_unit: MockModbusUnit,
) -> None:
    """Measured again at the confirmation, the slot can come out undetermined.

    The renames then ran for one slot while `None` was stored beside legacy
    ids, which claims nothing at the next setup.
    """
    from custom_components.sungrow_modbus.options_flow_ids import SungrowIdSteps

    entry = await _setup(hass, sungrow_unit, ENTITY_IDS_NEW)
    await async_wait_recording_done(hass)
    measured: list[str | None] = [""]

    async def slot(_self: object) -> str | None:
        return measured[-1]

    with patch.object(SungrowIdSteps, "_async_slot", slot):
        confirm = await _ask(hass, entry, ENTITY_IDS_MIGRATE)
        assert confirm["step_id"] == "entity_ids_legacy"
        # The package is removed while the confirmation page is open.
        measured.append(None)
        await _switch_confirm(hass, confirm)

    assert entry.data[CONF_ENTITY_IDS] == ENTITY_IDS_MIGRATE
    assert entry.data[CONF_LEGACY_SLOT] == ""


async def _switch_confirm(hass: HomeAssistant, confirm: dict) -> None:
    await hass.config_entries.options.async_configure(confirm["flow_id"], {})
    await hass.async_block_till_done()
    await async_wait_recording_done(hass)


def _name_and_assign(
    hass: HomeAssistant, entry: MockConfigEntry, registry: er.EntityRegistry
) -> None:
    """Do what Home Assistant's screen for a new device's name and area does.

    It sets both and then renames every entity to its automatic id
    (`config/entity_registry/get_automatic_entity_ids`).
    """
    area = ar.async_get(hass).async_get_or_create("Technik")
    devices = dr.async_get(hass)
    for device in dr.async_entries_for_config_entry(devices, entry.entry_id):
        devices.async_update_device(device.id, area_id=area.id, name_by_user="Mein WR")
    for held in er.async_entries_for_config_entry(registry, entry.entry_id):
        automatic = registry.async_regenerate_entity_id(held)
        if automatic != held.entity_id:
            registry.async_update_entity(held.entity_id, new_entity_id=automatic)


@pytest.mark.parametrize("reloaded", [False, True])
async def test_naming_the_device_keeps_the_adopted_ids(
    hass: HomeAssistant,
    recorder: None,
    sungrow_unit: MockModbusUnit,
    entity_registry: er.EntityRegistry,
    reloaded: bool,
) -> None:
    """#834: an area and a name at the end of setup took every YAML id away."""
    _yaml_package_was_here(entity_registry)
    entry = await _setup(hass, sungrow_unit, ENTITY_IDS_MIGRATE)
    if reloaded:
        assert await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()

    _name_and_assign(hass, entry, entity_registry)

    assert _where(entity_registry) == LEGACY_ID
    # One the package never had here follows the device, as everywhere.
    assert (
        entity_registry.async_get_entity_id(
            "sensor", DOMAIN, f"{SERIAL}_daily_pv_generation"
        )
        == "sensor.technik_mein_wr_daily_pv_generation"
    )


async def test_device_scoped_ids_still_follow_the_device(
    hass: HomeAssistant,
    recorder: None,
    sungrow_unit: MockModbusUnit,
    entity_registry: er.EntityRegistry,
) -> None:
    """Nothing is suggested for an entry on device-scoped ids."""
    entry = await _setup(hass, sungrow_unit, ENTITY_IDS_NEW)
    _name_and_assign(hass, entry, entity_registry)
    assert _where(entity_registry) == "sensor.technik_mein_wr_total_pv_generation"


async def test_the_way_back_after_naming_took_the_ids_is_one_step(
    hass: HomeAssistant,
    recorder: None,
    sungrow_unit: MockModbusUnit,
    entity_registry: er.EntityRegistry,
) -> None:
    """An entry an earlier release set up, renamed by naming its device."""
    _yaml_package_was_here(entity_registry)
    entry = await _setup(hass, sungrow_unit, ENTITY_IDS_MIGRATE)
    await async_wait_recording_done(hass)
    with patch("custom_components.sungrow_modbus.async_adopted_ids", return_value={}):
        assert await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
        _name_and_assign(hass, entry, entity_registry)
        await hass.async_block_till_done()
        await async_wait_recording_done(hass)
    assert _where(entity_registry) == "sensor.technik_mein_wr_total_pv_generation"
    assert entry.data[CONF_ENTITY_IDS] == ENTITY_IDS_MIGRATE

    confirm = await _ask(hass, entry, ENTITY_IDS_MIGRATE)
    assert confirm["step_id"] == "entity_ids_legacy"
    result = await hass.config_entries.options.async_configure(confirm["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()

    assert _where(entity_registry) == LEGACY_ID
    # And they stay there now.
    _name_and_assign(hass, entry, entity_registry)
    assert _where(entity_registry) == LEGACY_ID


async def test_a_german_system_still_leaves_for_english_ids(
    hass: HomeAssistant,
    recorder: None,
    sungrow_unit: MockModbusUnit,
    entity_registry: er.EntityRegistry,
) -> None:
    """A suggested id leaves no name in the registry to build another from."""
    hass.config.language = "de"
    _yaml_package_was_here(entity_registry)
    entry = await _setup(hass, sungrow_unit, ENTITY_IDS_MIGRATE)
    assert _where(entity_registry) == LEGACY_ID

    await _switch(hass, entry, sungrow_unit, ENTITY_IDS_NEW)

    assert _where(entity_registry) == MODERN_ID
