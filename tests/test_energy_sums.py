"""The repair for an Energy dashboard sum restarted by a long migration gap.

After more than the recorder's short-term retention between the YAML
package's last statistics and the integration's first start, an adopted
counter's sum restarts at 0 and the Energy dashboard shows that hour as minus
the whole series. These tests pin what the repair may and may not do: find
the restart and name it, write nothing until the owner confirms, then leave a
series with no negative hour and no issue. Every value is synthetic.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from freezegun.api import FrozenDateTimeFactory
import pytest
from pytest_homeassistant.common import MockConfigEntry, async_fire_time_changed
from pytest_homeassistant.components.recorder.common import (
    async_recorder_block_till_done,
    async_wait_recording_done,
)
from pytest_homeassistant.typing import RecorderInstanceContextManager

from custom_components.sungrow_modbus.const import DOMAIN
from custom_components.sungrow_modbus.energy_sums import (
    COUNTER_KEYS,
    async_check,
    async_find_jumps,
    async_setup as async_watch,
    issue_id,
)
from custom_components.sungrow_modbus.id_changes import WHY_TO_LEGACY, async_record
from custom_components.sungrow_modbus.repairs import async_create_fix_flow
from homeassistant.components.recorder import Recorder
from homeassistant.components.recorder.models import (
    StatisticData,
    StatisticMeanType,
    StatisticMetaData,
)
from homeassistant.components.recorder.statistics import (
    async_import_statistics,
    statistics_during_period,
)
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er, issue_registry as ir
from homeassistant.util import dt as dt_util

from .conftest import SERIAL

KEY = "total_pv_generation"
ENTITY_ID = f"sensor.{KEY}"

#: The integration's first start, half an hour into its first hour.
FIRST_START = datetime(2026, 3, 21, 9, 30, tzinfo=dt_util.UTC)
FIRST_HOUR = FIRST_START.replace(minute=0)

#: Where the YAML package's statistics stopped: 13 days before, past the
#: recorder's ten days of short-term statistics.
OLD_END = FIRST_HOUR - timedelta(days=13)
OLD_SUM = 5010.0


@pytest.fixture
async def mock_recorder_before_hass(
    async_test_recorder: RecorderInstanceContextManager,
) -> None:
    """Start the recorder before hass, as recorder tests must."""


@pytest.fixture(autouse=True)
async def recorder(hass: HomeAssistant, recorder_mock: Recorder) -> None:
    """Have a recorder to hold the statistics."""
    await async_recorder_block_till_done(hass)


def _metadata() -> StatisticMetaData:
    return StatisticMetaData(
        has_sum=True,
        mean_type=StatisticMeanType.NONE,
        name=None,
        source="recorder",
        statistic_id=ENTITY_ID,
        unit_class="energy",
        unit_of_measurement="kWh",
    )


def _rows(first: datetime, sums: list[float]) -> list[StatisticData]:
    return [
        StatisticData(start=first + timedelta(hours=i), sum=value, state=value)
        for i, value in enumerate(sums)
    ]


async def _import(hass: HomeAssistant, rows: list[StatisticData]) -> None:
    async_import_statistics(hass, _metadata(), rows)
    await async_wait_recording_done(hass)


async def _adopted(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    entry: MockConfigEntry | None = None,
) -> MockConfigEntry:
    """Return an entry whose counter took its legacy id at the first start."""
    assert KEY in COUNTER_KEYS
    freezer.move_to(FIRST_START)
    if entry is None:
        entry = MockConfigEntry(domain=DOMAIN, unique_id=SERIAL, title="SH10RT")
        entry.add_to_hass(hass)
    registered = er.async_get(hass).async_get_or_create(
        "sensor",
        DOMAIN,
        f"{SERIAL}_{KEY}",
        suggested_object_id=KEY,
        config_entry=entry,
    )
    assert registered.entity_id == ENTITY_ID
    return entry


async def _old_series(hass: HomeAssistant) -> None:
    """Record the YAML package's last eleven hours, its sum ending at `OLD_SUM`."""
    await _import(
        hass, _rows(OLD_END - timedelta(hours=10), [5000.0 + i for i in range(11)])
    )


def _hours(hass: HomeAssistant) -> list[Any]:
    return statistics_during_period(
        hass,
        FIRST_HOUR - timedelta(days=20),
        None,
        {ENTITY_ID},
        "hour",
        None,
        {"sum", "change"},
    )[ENTITY_ID]


async def test_a_restarted_sum_raises_the_issue_and_writes_nothing(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """The gap's restart is found, named with its size, and left alone."""
    entry = await _adopted(hass, freezer)
    await _old_series(hass)
    await _import(hass, _rows(FIRST_HOUR, [0.5, 1.5]))
    freezer.move_to(FIRST_HOUR + timedelta(hours=2, minutes=12))
    before = _hours(hass)

    assert await async_check(hass, entry, SERIAL) is False

    issue = ir.async_get(hass).async_get_issue(DOMAIN, issue_id(entry))
    assert issue is not None
    assert issue.is_fixable
    sensors = (issue.translation_placeholders or {})["sensors"]
    assert ENTITY_ID in sensors
    assert "5,009.5 kWh" in sensors

    # Opening the fix flow shows the same list and still writes nothing.
    flow: Any = await async_create_fix_flow(
        hass, issue_id(entry), dict(issue.data or {})
    )
    flow.hass = hass
    form = await flow.async_step_init()
    assert form["type"] == FlowResultType.FORM
    assert ENTITY_ID in form["description_placeholders"]["sensors"]
    await async_wait_recording_done(hass)
    assert _hours(hass) == before


async def test_confirming_continues_the_series_and_takes_the_issue_down(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """After the confirm no hour is negative, and a second look finds nothing."""
    entry = await _adopted(hass, freezer)
    await _old_series(hass)
    await _import(hass, _rows(FIRST_HOUR, [0.5, 1.5]))
    freezer.move_to(FIRST_HOUR + timedelta(hours=2, minutes=12))
    await async_check(hass, entry, SERIAL)
    issue = ir.async_get(hass).async_get_issue(DOMAIN, issue_id(entry))
    assert issue is not None

    flow: Any = await async_create_fix_flow(
        hass, issue_id(entry), dict(issue.data or {})
    )
    flow.hass = hass
    result = await flow.async_step_confirm({})
    assert result["type"] == FlowResultType.CREATE_ENTRY
    await async_wait_recording_done(hass)

    # The migration guide's repair: the first new hour continues the old
    # final sum, and every later hour keeps its own growth.
    hours = _hours(hass)
    assert [row["sum"] for row in hours[-2:]] == [
        pytest.approx(OLD_SUM),
        pytest.approx(OLD_SUM + 1.0),
    ]
    assert all(row["change"] >= 0 for row in hours)
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id(entry)) is None

    # Idempotent: the next start finds nothing to repair.
    assert await async_find_jumps(hass, entry, SERIAL) == ([], False)
    await async_check(hass, entry, SERIAL)
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id(entry)) is None


@pytest.mark.parametrize("how", ["switched", "added again"])
async def test_a_sum_restarted_long_after_the_first_setup_is_found(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, how: str
) -> None:
    """The id was taken later than the registry entry says it was created.

    A switch to legacy ids removes the entry and creates it again, and so does
    deleting the config entry and adding it: both times the registry hands the
    first creation back, and the window looked for the jump weeks too early.
    """
    freezer.move_to(FIRST_START - timedelta(days=30))
    first = MockConfigEntry(domain=DOMAIN, unique_id=SERIAL, title="SH10RT")
    first.add_to_hass(hass)
    registry = er.async_get(hass)
    modern = registry.async_get_or_create(
        "sensor",
        DOMAIN,
        f"{SERIAL}_{KEY}",
        suggested_object_id=f"sh10rt_{KEY}",
        config_entry=first,
    )
    registry.async_remove(modern.entity_id)
    if how == "switched":
        # The old id is taken, so the created entry gets the one it asks for.
        hass.states.async_set(modern.entity_id, "1")
        entry = await _adopted(hass, freezer, first)
        await async_record(hass, entry, {modern.entity_id: ENTITY_ID}, WHY_TO_LEGACY)
    else:
        hass.states.async_set(modern.entity_id, "1")
        entry = await _adopted(hass, freezer)
    adopted = registry.async_get(ENTITY_ID)
    assert adopted is not None
    assert adopted.created_at < FIRST_HOUR - timedelta(days=20)
    await _old_series(hass)
    await _import(hass, _rows(FIRST_HOUR, [0.5, 1.5]))
    freezer.move_to(FIRST_HOUR + timedelta(hours=2, minutes=12))

    jumps, pending = await async_find_jumps(hass, entry, SERIAL)

    assert [(jump.statistic_id, jump.start) for jump in jumps] == [
        (ENTITY_ID, FIRST_HOUR)
    ]
    assert not pending


async def test_a_continuous_series_raises_nothing(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """A sum that carried on across the switch is no restart."""
    entry = await _adopted(hass, freezer)
    await _import(
        hass, _rows(FIRST_HOUR - timedelta(hours=3), [5000.0, 5001.0, 5002.0, 5002.5])
    )
    freezer.move_to(FIRST_HOUR + timedelta(hours=1, minutes=12))

    assert await async_check(hass, entry, SERIAL) is False
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id(entry)) is None


async def test_no_compiled_hour_yet_is_pending_not_an_issue(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """At the first start itself the first hour is still to come: look again."""
    entry = await _adopted(hass, freezer)
    await _old_series(hass)

    assert await async_check(hass, entry, SERIAL) is True
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id(entry)) is None


async def test_the_watch_looks_again_once_the_first_hour_is_compiled(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Set up at the first start, the issue appears after its first hour."""
    entry = await _adopted(hass, freezer)
    await _old_series(hass)
    async_watch(hass, entry, SERIAL)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id(entry)) is None

    await _import(hass, _rows(FIRST_HOUR, [0.5]))
    freezer.move_to(FIRST_HOUR + timedelta(hours=1, minutes=12))
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)
    await async_wait_recording_done(hass)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id(entry)) is not None
