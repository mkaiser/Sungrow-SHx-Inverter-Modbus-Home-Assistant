"""The day's import and export from the totals, where 13036 and 13045 fall behind.

jusmop's SH15T read 0 at both all afternoon while the totals beside them rose
(#786), and an SH15T on P073 let 13036 stand at whatever it had reached (#832).
What must not happen is the same to an inverter whose counters work.
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime
import json
from unittest.mock import patch

from modbus_connection.mock import MockModbusUnit
import pytest

from sungrow_modbus import SungrowInverter
from sungrow_modbus.hybrid_inverter.grid_day import GridDay

NAME = "daily_exported_energy"
#: The inverter's clock runs an hour ahead of UTC here.
AHEAD = 3600


def _at(day: int, hour: int, minute: int = 0) -> float:
    """Return the moment the inverter's clock reads this, in December."""
    return datetime(2026, 12, day, hour, minute, tzinfo=UTC).timestamp() - AHEAD


class _House:
    """Counters a test moves, and the readings made of them."""

    def __init__(self) -> None:
        self.day = GridDay()
        self.day.note_clock(_at(1, 12), datetime(2026, 12, 1, 12, tzinfo=UTC))
        self.daily, self.total = 0.0, 1890.1

    def poll(self, at: float, *, rise: float = 0.0, daily: float = 0.0) -> None:
        self.total = round(self.total + rise, 1)
        self.daily = daily
        self.day.update(at, {NAME: self.daily, "total_exported_energy": self.total}.get)

    @property
    def value(self) -> float | None:
        return self.day.value(NAME)


@pytest.fixture
def stuck() -> _House:
    """Return an inverter found out: 1.2 kWh out with the daily register at 0."""
    house = _House()
    house.poll(_at(1, 12))
    for minute in range(1, 4):
        house.poll(_at(1, 12, minute), rise=0.4)
    for minute in range(4, 6):
        house.poll(_at(1, 12, minute))
    return house


def test_a_register_at_zero_beside_a_rising_total_gives_way(stuck: _House) -> None:
    assert stuck.value == 1.2
    stuck.poll(_at(1, 13), rise=2.0)
    assert stuck.value == 3.2


def test_a_day_without_grid_energy_is_taken_at_its_word() -> None:
    house = _House()
    for minute in range(30):
        house.poll(_at(1, 12, minute))
    assert house.value is None
    assert not house.day.worth_keeping


def test_a_register_that_counts_is_never_replaced() -> None:
    """Not even when the inverter zeroes it before its clock says midnight."""
    house = _House()
    house.poll(_at(1, 12), daily=3.0)
    house.poll(_at(1, 23, 40), rise=6.0, daily=9.0)
    for minute in range(41, 60):
        house.poll(_at(1, 23, minute), daily=0.0)
    assert house.value is None
    assert not house.day.worth_keeping


def test_the_day_begins_at_the_inverters_midnight(stuck: _House) -> None:
    stuck.poll(_at(1, 23, 59), rise=5.0)
    assert stuck.value == 6.2
    stuck.poll(_at(2, 0, 0), rise=0.1)
    # Counted from the last total of the old day.
    assert stuck.value == 0.1


def test_a_night_offline_counts_from_the_first_total_read(stuck: _House) -> None:
    """What was traded before midnight and after it cannot be told apart."""
    stuck.poll(_at(2, 9), rise=8.0)
    assert stuck.value == 0.0
    stuck.poll(_at(2, 9, 1), rise=0.3)
    assert stuck.value == 0.3


def test_a_register_that_moves_again_has_not_made_up_what_it_missed(
    stuck: _House,
) -> None:
    """The day fell from 4.8 to 0.9 kWh when the register left 0 (#832)."""
    stuck.poll(_at(1, 13), rise=3.6)
    assert stuck.value == 4.8
    stuck.poll(_at(1, 14), rise=0.1, daily=0.9)
    assert stuck.value == 4.9


def test_a_register_is_believed_again_after_a_day_it_kept_up(stuck: _House) -> None:
    stuck.poll(_at(1, 23, 59))
    stuck.poll(_at(2, 0, 0))
    for minute in range(1, 21):
        stuck.poll(_at(2, 12, minute), rise=0.1, daily=minute / 10)
    assert stuck.value == 2.0
    stuck.poll(_at(2, 23, 59), daily=2.0)
    stuck.poll(_at(3, 0, 0))
    assert stuck.value is None


def test_a_day_without_grid_energy_proves_no_register(stuck: _House) -> None:
    stuck.poll(_at(2, 0, 0))
    stuck.poll(_at(3, 0, 0))
    assert stuck.value is not None


def test_a_register_that_stands_above_zero_gives_way() -> None:
    """It counted to 1.8 kWh, then stood there, one step in an hour."""
    house = _House()
    house.poll(_at(1, 9))
    for minute in range(1, 19):
        house.poll(_at(1, 9, minute), rise=0.1, daily=minute / 10)
    assert house.value is None
    for minute in range(20, 28):
        house.poll(_at(1, 9, minute), rise=0.3, daily=1.8 if minute < 23 else 1.9)
    assert house.value == 4.2


def test_a_day_first_read_late_starts_from_what_the_register_holds() -> None:
    house = _House()
    house.poll(_at(1, 15), daily=3.0)
    for minute in range(1, 5):
        house.poll(_at(1, 15, minute), rise=0.5, daily=3.0)
    assert house.value == 5.0


def test_a_day_in_large_steps_is_not_falling_behind() -> None:
    """Rare polls: each counter moves by several kWh between two of them."""
    house = _House()
    house.poll(_at(1, 8), daily=0.4)
    for hour in range(9, 23):
        house.poll(_at(1, hour), rise=3.0, daily=round(0.4 + (hour - 8) * 2.9, 1))
    assert house.value is None
    assert not house.day.worth_keeping


@pytest.mark.parametrize("misread", [-1800.0, 900.0])
def test_one_misread_total_changes_nothing(stuck: _House, misread: float) -> None:
    stuck.poll(_at(1, 12, 6), rise=misread)
    assert stuck.value == 1.2
    stuck.poll(_at(1, 12, 7), rise=-misread)
    assert stuck.value == 1.2


def test_a_total_that_stays_elsewhere_starts_over(stuck: _House) -> None:
    stuck.poll(_at(1, 12, 6), rise=-1800.0)
    stuck.poll(_at(1, 12, 7))
    stuck.poll(_at(1, 12, 8))
    assert stuck.value == 0.0


def test_a_restart_keeps_the_day(stuck: _House) -> None:
    kept = json.loads(json.dumps(stuck.day.as_dict()))
    assert stuck.day.worth_keeping
    stuck.day = GridDay()
    stuck.day.restore(kept)
    stuck.poll(_at(1, 15), rise=1.0)
    assert stuck.value == 2.2


def test_a_file_from_an_earlier_version_keeps_the_day() -> None:
    house = _House()
    house.day.restore(
        {
            "offset": 3600.0,
            "counters": {
                NAME: {
                    "day": "2026-12-01",
                    "baseline": 1888.1,
                    "last": 1890.1,
                    "at": _at(1, 12),
                    "moved": False,
                    "stuck": True,
                    "proof": 3,
                    "doubted": 0,
                }
            },
        }
    )
    house.poll(_at(1, 13), rise=1.0)
    assert house.value == 3.0


def test_a_file_that_makes_no_sense_is_left_out() -> None:
    day = GridDay()
    day.restore({"counters": {NAME: {"day": "2026-12-01"}, "other": {}}})
    assert day.value(NAME) is None


def test_a_kept_counter_with_a_wrong_value_is_left_out(stuck: _House) -> None:
    """The right keys and a null would fail in every later poll."""
    kept = json.loads(json.dumps(stuck.day.as_dict()))
    kept["counters"][NAME]["baseline"] = None
    day = GridDay()
    day.restore(kept)
    assert day.value(NAME) is None


def test_without_the_inverters_clock_nothing_is_judged() -> None:
    house = _House()
    house.day = GridDay()
    house.day.note_clock(_at(1, 0), datetime(2026, 12, 1, 0, 30, tzinfo=UTC))
    for minute in range(10):
        house.poll(_at(1, 12, minute), rise=1.0)
    assert house.value is None


@pytest.fixture
def clock() -> Iterator[list[float]]:
    """Hold the time the device takes its readings at."""
    now = [_at(1, 12)]
    with patch(
        "sungrow_modbus.hybrid_inverter.device.time.time", side_effect=lambda: now[0]
    ):
        yield now


async def test_the_house_consumption_uses_the_day_and_the_registers_stay_raw(
    sungrow_unit: MockModbusUnit, clock: list[float]
) -> None:
    """`_consumed` subtracts what left; `field` is still what 13045 holds."""
    for offset, part in enumerate((2026, 12, 1, 12, 0, 0)):
        sungrow_unit.holding[4999 + offset] = part
    sungrow_unit.input |= {13001: 200, 13044: 0, 13045: 18901, 13046: 0}
    inverter = SungrowInverter(sungrow_unit)
    await inverter.async_update()
    before = inverter.derived.daily_consumed_energy
    assert before is not None

    await inverter.async_update_tier("medium")
    sungrow_unit.input[13045] += 20  # 2.0 kWh
    for _ in range(3):
        clock[0] += 60
        await inverter.async_update_tier("medium")

    assert inverter.field(NAME) == 0
    assert inverter.shown(NAME) == 2.0
    assert inverter.derived.daily_consumed_energy == pytest.approx(before - 2.0)


def _night(house: _House, day: int) -> None:
    """Let the daily register creep to 1.7 kWh with the total standing (#832)."""
    for step in range(18):
        house.poll(_at(day, step // 2, step % 2 * 30), daily=step / 10)


def test_a_register_that_ran_ahead_gives_way_after_a_kilowatt_hour() -> None:
    """Its lead of the night is no credit for standing still by day."""
    house = _House()
    _night(house, 2)
    assert house.value is None
    for minute in range(1, 11):
        house.poll(_at(2, 13, minute), rise=0.1, daily=1.7)
    for minute in range(11, 13):
        house.poll(_at(2, 13, minute), daily=1.7)
    assert house.value == 1.0


def test_a_day_it_ran_ahead_is_no_day_it_kept_up(stuck: _House) -> None:
    stuck.poll(_at(1, 23, 59))
    _night(stuck, 2)
    assert stuck.value == 0.0
    for minute in range(1, 21):
        stuck.poll(_at(2, 13, minute), rise=0.1, daily=round(1.7 + minute / 10, 1))
    stuck.poll(_at(2, 23, 59), daily=3.7)
    stuck.poll(_at(3, 0, 0))
    assert stuck.value == 0.0


def test_a_total_that_never_counts_leaves_the_register_alone() -> None:
    house = _House()
    for hour in range(8, 23):
        house.poll(_at(2, hour), daily=hour - 8.0)
    assert house.value is None


def test_a_register_zeroed_late_is_believed_again(stuck: _House) -> None:
    """It holds the old day's figure for some polls into the new one."""
    stuck.poll(_at(1, 23, 59))
    stuck.poll(_at(2, 0, 0))
    for minute in range(1, 21):
        stuck.poll(_at(2, 12, minute), rise=0.1, daily=minute / 10)
    stuck.poll(_at(2, 23, 59), daily=2.0)
    for minute in range(3):
        stuck.poll(_at(3, 0, minute), daily=2.0)
    assert stuck.value is None
    for minute in range(3, 6):
        stuck.poll(_at(3, 0, minute), daily=0.0)
    assert stuck.value is None
