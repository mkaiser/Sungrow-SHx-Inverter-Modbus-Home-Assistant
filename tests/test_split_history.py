"""Joining the years the YAML package left under an older id.

The package's own updates gave some sensors a second entity (`_2`) and left
the years before under the plain id. These tests pin what the repair finds and
what it may write: older hours in front, no hour of the living series changed,
one sum through both. Against a real recorder; every value is synthetic.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.components.recorder.common import (
    async_recorder_block_till_done,
    async_wait_recording_done,
)
from pytest_homeassistant.typing import RecorderInstanceContextManager

from custom_components.sungrow_modbus import id_changes
from custom_components.sungrow_modbus.const import DOMAIN
from custom_components.sungrow_modbus.repairs import async_create_fix_flow
from custom_components.sungrow_modbus.split_history import (
    Counter,
    Point,
    async_check,
    async_find,
    issue_id,
)
from homeassistant.components.recorder import Recorder, get_instance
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

LIFETIME = "total_consumed_energy"
DAILY = "daily_consumed_energy"
POWER = "meter_active_power"

#: The hour the package's update made the second entity.
UPDATE = datetime(2025, 3, 10, 12, tzinfo=dt_util.UTC)


@pytest.fixture
async def mock_recorder_before_hass(
    async_test_recorder: RecorderInstanceContextManager,
) -> None:
    """Start the recorder before hass, as recorder tests must."""


@pytest.fixture(autouse=True)
async def recorder(hass: HomeAssistant, recorder_mock: Recorder) -> None:
    """Have a recorder to hold the statistics."""
    await hass.config.async_set_time_zone("UTC")
    await async_recorder_block_till_done(hass)


def _counted(entity_id: str, unit: str = "kWh") -> StatisticMetaData:
    return StatisticMetaData(
        has_sum=True,
        mean_type=StatisticMeanType.NONE,
        name=None,
        source="recorder",
        statistic_id=entity_id,
        unit_class="energy",
        unit_of_measurement=unit,
    )


def _measured(entity_id: str) -> StatisticMetaData:
    return StatisticMetaData(
        has_sum=False,
        mean_type=StatisticMeanType.ARITHMETIC,
        name=None,
        source="recorder",
        statistic_id=entity_id,
        unit_class="power",
        unit_of_measurement="W",
    )


async def _record(
    hass: HomeAssistant,
    metadata: StatisticMetaData,
    first: datetime,
    rows: list[dict[str, float]],
) -> None:
    async_import_statistics(
        hass,
        metadata,
        [
            StatisticData(start=first + timedelta(hours=i), **row)
            for i, row in enumerate(rows)
        ],
    )
    await async_wait_recording_done(hass)


@pytest.fixture
def entry(hass: HomeAssistant) -> MockConfigEntry:
    entry = MockConfigEntry(domain=DOMAIN, unique_id=SERIAL, title="SH10RT")
    entry.add_to_hass(hass)
    return entry


def _adopted(hass: HomeAssistant, entry: MockConfigEntry, key: str) -> str:
    """Register an entity adopted on the id the package's second one had."""
    held = er.async_get(hass).async_get_or_create(
        "sensor",
        DOMAIN,
        f"{SERIAL}_{key}",
        suggested_object_id=f"{key}_2",
        config_entry=entry,
    )
    assert held.entity_id == f"sensor.{key}_2"
    return held.entity_id


def _hours(hass: HomeAssistant, entity_id: str) -> list[dict[str, Any]]:
    return [
        {name: row.get(name) for name in ("start", "state", "sum", "change", "mean")}
        for row in statistics_during_period(
            hass,
            dt_util.utc_from_timestamp(0),
            None,
            {entity_id},
            "hour",
            None,
            {"state", "sum", "change", "mean"},
        ).get(entity_id, [])
    ]


async def _confirm(hass: HomeAssistant, entry: MockConfigEntry) -> dict[str, Any]:
    """Confirm the repair, and return what it showed."""
    issue = ir.async_get(hass).async_get_issue(DOMAIN, issue_id(entry))
    assert issue is not None
    flow: Any = await async_create_fix_flow(
        hass, issue_id(entry), dict(issue.data or {})
    )
    flow.hass = hass
    form = await flow.async_step_init()
    assert form["type"] is FlowResultType.FORM
    result = await flow.async_step_confirm({})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await async_wait_recording_done(hass)
    return form["description_placeholders"]


async def _lifetime(hass: HomeAssistant, entry: MockConfigEntry) -> str:
    """Record a lifetime counter's older hours, and the living entity's."""
    new = _adopted(hass, entry, LIFETIME)
    old = f"sensor.{LIFETIME}"
    # The package's sums, whatever they were: they are not used.
    await _record(
        hass,
        _counted(old),
        UPDATE - timedelta(hours=4),
        [{"state": 5000.0 + i, "sum": 77.0 * i} for i in range(4)],
    )
    await _record(
        hass,
        _counted(new),
        UPDATE,
        [{"state": 5004.5 + i, "sum": 0.5 + i} for i in range(3)],
    )
    return new


async def test_a_lifetime_counter_becomes_one_line(
    hass: HomeAssistant, entry: MockConfigEntry
) -> None:
    new = await _lifetime(hass, entry)
    living = _hours(hass, new)

    await async_check(hass, entry)
    shown = await _confirm(hass, entry)

    assert f"`sensor.{LIFETIME}` → `{new}`: 2025-03-10 - 2025-03-10" in shown["series"]
    hours = _hours(hass, new)
    assert [row["state"] for row in hours] == [
        *(5000.0, 5001.0, 5002.0, 5003.0),
        *(5004.5, 5005.5, 5006.5),
    ]
    assert [row["change"] for row in hours] == [0, 1, 1, 1, 1.5, 1, 1]
    # What the living entity recorded is there as it was, but for the constant.
    assert [row["state"] for row in hours[-3:]] == [row["state"] for row in living]
    assert [row["change"] for row in hours[-2:]] == [
        row["change"] for row in living[-2:]
    ]
    # And the old series stays.
    assert len(_hours(hass, f"sensor.{LIFETIME}")) == 4


async def test_it_is_joined_once(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    new = await _lifetime(hass, entry)
    await async_check(hass, entry)
    await _confirm(hass, entry)
    after = _hours(hass, new)

    assert await async_find(hass, entry) == []
    await async_check(hass, entry)
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id(entry)) is None
    assert _hours(hass, new) == after


async def test_cut_off_after_the_shift_it_finishes_the_next_time(
    hass: HomeAssistant, entry: MockConfigEntry, monkeypatch: pytest.MonkeyPatch
) -> None:
    new = await _lifetime(hass, entry)
    await async_check(hass, entry)
    with monkeypatch.context() as patched:
        patched.setattr(
            "homeassistant.components.recorder.statistics.async_import_statistics",
            lambda *_: None,
        )
        await _confirm(hass, entry)
    assert len(_hours(hass, new)) == 3

    await async_check(hass, entry)
    await _confirm(hass, entry)
    assert [row["change"] for row in _hours(hass, new)] == [0, 1, 1, 1, 1.5, 1, 1]


async def test_a_daily_counter_is_counted_from_its_values(
    hass: HomeAssistant, entry: MockConfigEntry
) -> None:
    """Two evenings and mornings: a new day counts from 0, a misread not at all."""
    new = _adopted(hass, entry, DAILY)
    first = datetime(2025, 3, 9, 21, tzinfo=dt_util.UTC)
    states = [10.0, 11.0, 12.0, 0.5, 900.0, 1.5]
    await _record(
        hass,
        _counted(f"sensor.{DAILY}"),
        first,
        [{"state": state, "sum": 1000.0 * i} for i, state in enumerate(states)],
    )
    await _record(
        hass,
        _counted(new),
        first + timedelta(hours=6),
        [{"state": 2.0, "sum": 291.0}, {"state": 2.5, "sum": 291.5}],
    )

    await async_check(hass, entry)
    await _confirm(hass, entry)

    hours = _hours(hass, new)
    assert [row["state"] for row in hours] == [10.0, 11.0, 12.0, 0.5, 1.5, 2.0, 2.5]
    assert [row["change"] for row in hours] == [0, 1, 1, 0.5, 1, 0.5, 0.5]


async def test_a_measurement_is_copied_as_it_is(
    hass: HomeAssistant, entry: MockConfigEntry
) -> None:
    new = _adopted(hass, entry, POWER)
    await _record(
        hass,
        _measured(f"sensor.{POWER}"),
        UPDATE - timedelta(hours=2),
        # The second hour is after the update already: the living entity's stays.
        [{"mean": value, "min": value, "max": value} for value in (100, 200, 999)],
    )
    await _record(hass, _measured(new), UPDATE, [{"mean": 300, "min": 300, "max": 300}])

    await async_check(hass, entry)
    await _confirm(hass, entry)

    assert [row["mean"] for row in _hours(hass, new)] == [100, 200, 300]


async def test_the_pair_goes_into_the_list_and_raises_no_second_repair(
    hass: HomeAssistant, entry: MockConfigEntry
) -> None:
    new = await _lifetime(hass, entry)
    await async_check(hass, entry)
    await async_check(hass, entry)

    changes = (await id_changes.async_load(hass, entry))["changes"]
    assert [(c["old"], c["new"], c["why"]) for c in changes] == [
        (f"sensor.{LIFETIME}", new, id_changes.WHY_SPLIT)
    ]
    issues = ir.async_get(hass)
    assert issues.async_get_issue(DOMAIN, id_changes.issue_id(entry)) is None


async def test_after_a_move_the_number_is_known_from_the_list(
    hass: HomeAssistant, entry: MockConfigEntry
) -> None:
    """On a device-scoped id, only the recorded change still shows the `_2`."""
    adopted = await _lifetime(hass, entry)
    new = f"sensor.sh10rt_{LIFETIME}"
    registry = er.async_get(hass)
    registry.async_update_entity(adopted, new_entity_id=new)
    await id_changes.async_record(hass, entry, {adopted: new}, id_changes.WHY_MOVED)
    await _record(hass, _counted(new), UPDATE, [{"state": 5004.5, "sum": 0.5}])

    assert [(s.old, s.new) for s in await async_find(hass, entry)] == [
        (f"sensor.{LIFETIME}", new)
    ]
    await async_check(hass, entry)
    # Both changes follow a later rename: the move's and the older series'.
    registry.async_update_entity(new, new_entity_id="sensor.house")
    changes = (await id_changes.async_load(hass, entry))["changes"]
    assert {c["old"]: c["new"] for c in changes} == {
        adopted: "sensor.house",
        f"sensor.{LIFETIME}": "sensor.house",
    }


async def test_nothing_is_offered_where_it_does_not_belong(
    hass: HomeAssistant, entry: MockConfigEntry
) -> None:
    """No number, another unit, a plain id somebody uses, or no older hour."""
    registry = er.async_get(hass)
    plain = registry.async_get_or_create(
        "sensor",
        DOMAIN,
        f"{SERIAL}_total_pv_generation",
        suggested_object_id="total_pv_generation",
        config_entry=entry,
    )
    await _record(hass, _counted(plain.entity_id), UPDATE, [{"state": 1, "sum": 1}])

    other_unit = _adopted(hass, entry, LIFETIME)
    await _record(
        hass,
        _counted(f"sensor.{LIFETIME}", "MWh"),
        UPDATE - timedelta(hours=1),
        [{"state": 5, "sum": 5}],
    )
    await _record(hass, _counted(other_unit), UPDATE, [{"state": 5000, "sum": 1}])

    in_use = _adopted(hass, entry, POWER)
    await _record(
        hass,
        _measured(f"sensor.{POWER}"),
        UPDATE - timedelta(hours=1),
        [{"mean": 1, "min": 1, "max": 1}],
    )
    await _record(hass, _measured(in_use), UPDATE, [{"mean": 1, "min": 1, "max": 1}])
    hass.states.async_set(f"sensor.{POWER}", "5")

    beside = _adopted(hass, entry, DAILY)
    for entity_id in (beside, f"sensor.{DAILY}"):
        await _record(hass, _counted(entity_id), UPDATE, [{"state": 1, "sum": 1}])

    assert await async_find(hass, entry) == []


async def _taking_turns(hass: HomeAssistant, entry: MockConfigEntry) -> str:
    """Record a counter the two ids took turns in, as in #836.

    The plain id for 4 hours, `_2` for 3, the plain one for 30, `_2` again.
    """
    new = _adopted(hass, entry, LIFETIME)
    old = _counted(f"sensor.{LIFETIME}")
    await _record(
        hass,
        old,
        UPDATE - timedelta(hours=4),
        [{"state": 5000.0 + i, "sum": 77.0 * i} for i in range(4)],
    )
    await _record(
        hass,
        _counted(new),
        UPDATE,
        [{"state": 5004.0 + i, "sum": 1.0 + i} for i in range(3)],
    )
    await _record(
        hass,
        old,
        UPDATE + timedelta(hours=3),
        [{"state": 5007.0 + i, "sum": 9.0 * i} for i in range(30)],
    )
    # The living sum went on as if nothing had been counted meanwhile.
    await _record(
        hass,
        _counted(new),
        UPDATE + timedelta(hours=33),
        [{"state": 5037.0 + i, "sum": 3.0 + i} for i in range(3)],
    )
    return new


async def test_a_gap_is_filled_too(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    new = await _taking_turns(hass, entry)
    await async_check(hass, entry)
    shown = await _confirm(hass, entry)

    assert shown["series"] == (
        f"- `sensor.{LIFETIME}` → `{new}`: "
        "2025-03-10 - 2025-03-10, 2025-03-10 - 2025-03-11"
    )
    hours = _hours(hass, new)
    assert [row["state"] for row in hours] == [5000.0 + i for i in range(40)]
    assert [row["sum"] for row in hours] == [float(i) for i in range(40)]
    assert await async_find(hass, entry) == []


async def test_a_gap_is_offered_after_a_join_that_left_it(
    hass: HomeAssistant, entry: MockConfigEntry
) -> None:
    """Whoever confirmed it in 1.0.12 has the older hours, and still the gap."""
    new = await _taking_turns(hass, entry)
    await _record(
        hass,
        _counted(new),
        UPDATE - timedelta(hours=4),
        [{"state": 5000.0 + i, "sum": float(i)} for i in range(4)],
    )
    get_instance(hass).async_adjust_statistics(new, UPDATE, 3.0, "kWh")
    await async_wait_recording_done(hass)

    await async_check(hass, entry)
    shown = await _confirm(hass, entry)
    assert shown["series"].endswith(": 2025-03-10 - 2025-03-11")
    assert [row["sum"] for row in _hours(hass, new)] == [float(i) for i in range(40)]


async def test_cut_off_between_two_shifts_it_finishes_the_next_time(
    hass: HomeAssistant, entry: MockConfigEntry, monkeypatch: pytest.MonkeyPatch
) -> None:
    new = await _taking_turns(hass, entry)
    (split,) = await async_find(hass, entry)
    assert len(split.shifts) == 2
    start, shift = split.shifts[0]
    get_instance(hass).async_adjust_statistics(new, start, shift, "kWh")
    await async_wait_recording_done(hass)

    await async_check(hass, entry)
    await _confirm(hass, entry)
    assert [row["sum"] for row in _hours(hass, new)] == [float(i) for i in range(40)]


async def test_a_misread_in_a_gap_is_left_out_for_good(
    hass: HomeAssistant, entry: MockConfigEntry
) -> None:
    """A day of misreads is a gap of its own, and is not offered again."""
    new = _adopted(hass, entry, LIFETIME)
    await _record(hass, _counted(new), UPDATE, [{"state": 5000, "sum": 0}])
    states = [5001.0, *(0.0 if i % 2 else 90000.0 for i in range(25)), 5002.0]
    await _record(
        hass,
        _counted(f"sensor.{LIFETIME}"),
        UPDATE + timedelta(hours=1),
        [{"state": state, "sum": 0} for state in states],
    )
    await _record(
        hass,
        _counted(new),
        UPDATE + timedelta(hours=28),
        [{"state": 5003, "sum": 0}],
    )
    await async_check(hass, entry)
    await _confirm(hass, entry)
    assert [(row["state"], row["sum"]) for row in _hours(hass, new)] == [
        *((5000, 0), (5001, 1), (5002, 2), (5003, 3)),
    ]
    assert await async_find(hass, entry) == []


async def test_a_measurements_gap_is_filled(
    hass: HomeAssistant, entry: MockConfigEntry
) -> None:
    new = _adopted(hass, entry, POWER)
    for hour, value in ((0, 1), (25, 3)):
        await _record(
            hass,
            _measured(new),
            UPDATE + timedelta(hours=hour),
            [{"mean": value, "min": value, "max": value}],
        )
    await _record(
        hass,
        _measured(f"sensor.{POWER}"),
        UPDATE,
        [{"mean": 2, "min": 2, "max": 2}] * 26,
    )
    await async_check(hass, entry)
    await _confirm(hass, entry)
    assert [row["mean"] for row in _hours(hass, new)] == [1, *[2] * 24, 3]


@pytest.mark.parametrize("resumes", [True, False])
async def test_no_gap_is_no_repair(
    hass: HomeAssistant, entry: MockConfigEntry, resumes: bool
) -> None:
    """Hours around a restart, and hours the living series has not passed yet."""
    new = _adopted(hass, entry, LIFETIME)
    await _record(hass, _counted(new), UPDATE, [{"state": 5000, "sum": 0}])
    missing = 23 if resumes else 40
    await _record(
        hass,
        _counted(f"sensor.{LIFETIME}"),
        UPDATE + timedelta(hours=1),
        [{"state": 5001.0 + i, "sum": 0} for i in range(missing)],
    )
    if resumes:
        await _record(
            hass,
            _counted(new),
            UPDATE + timedelta(hours=24),
            [{"state": 5024, "sum": 24}],
        )
    assert await async_find(hass, entry) == []


def _sums(states: list[float], *, daily: bool = False) -> list[float | None]:
    counter = Counter(daily=daily, scale=1.0)
    return [
        counter.sum if counter.add(Point(UPDATE + timedelta(hours=i), state)) else None
        for i, state in enumerate(states)
    ]


def test_a_misread_is_left_out_and_a_new_count_taken_up() -> None:
    assert _sums([5000, 5001, 0, 5002]) == [0, 1, None, 2]
    assert _sums([5000, 5001, 90000, 5002]) == [0, 1, None, 2]
    # A replaced inverter starts at 0 and stays there.
    assert _sums([5000, 5001, 0, 2, 3]) == [0, 1, None, 3, 4]
    # Computed from counters read at different moments, it may fall a little.
    assert _sums([5000, 4999.5, 5001]) == [0, -0.5, 1]


def test_a_counter_catches_up_after_a_gap() -> None:
    counter = Counter(daily=False, scale=1.0)
    counter.add(Point(UPDATE, 5000))
    assert counter.add(Point(UPDATE + timedelta(days=30), 5900))
    assert counter.sum == 900
