"""The capability test's timed windows: forced charging and the discharge schedules.

Both write a schedule and judge it by what the battery then does, and both must
leave every word of the schedule exactly where they found it. The mock inverter
here reacts the way the checks assume a real one does -- a forced-charging
window around now starts a charge, discharge windows away from now stop a
discharge -- so what is tested is the procedure: when it runs, what it writes,
in what order, and that the restore puts each word back.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from modbus_connection import (
    IllegalDataAddressError,
    ModbusTimeoutError,
    ServerDeviceFailureError,
)
from modbus_connection.mock import MockModbusUnit
import pytest

from sungrow_modbus.capability_test import CONFIRMED, CapabilityTest
from sungrow_modbus.capability_test.choosing import window_around, window_away
from sungrow_modbus.capability_test.probes import CHARGE_WINDOW, DISCHARGE_WINDOW
from sungrow_modbus.capability_test.records import EffectResult, Sample
from sungrow_modbus.capability_test.verdicts import (
    INCONCLUSIVE,
    NO_EFFECT,
    REFUSED,
    TWO_ANSWERS,
)

from .conftest import preflighted_run as _run

#: Protocol addresses, one below the registers.
CLOCK = 4999  # holding 5000-5005
BATTERY_POWER = 5213  # input 5214-5215, int32 low word first
SOC = 13022  # input 13023, 0.1 %
MAX_SOC = 13057  # holding 13058, 0.1 %
CHARGE_ENABLE = 33207  # holding 33208
CHARGE_BLOCK = range(33207, 33219)  # holding 33208-33219
WEEKDAY = range(33150, 33158)  # holding 33151-33158
WEEKEND_ENABLE = 33178  # holding 33179
WEEKEND = range(33179, 33187)  # holding 33180-33187


def _battery(unit: MockModbusUnit, watts: int) -> None:
    """Set battery power; negative is charging, as the inverter reports it."""
    word = watts & 0xFFFFFFFF
    unit.input[BATTERY_POWER] = word & 0xFFFF
    unit.input[BATTERY_POWER + 1] = word >> 16


@pytest.fixture
def house(sungrow_unit: MockModbusUnit) -> MockModbusUnit:
    """Return an SH10RT at 50 %, 14:00 on a Saturday, scheduled as peter-sm's."""
    unit = sungrow_unit
    unit.holding.update(
        dict(zip(range(CLOCK, CLOCK + 6), (2026, 10, 31, 14, 0, 0), strict=True))
    )
    unit.input[SOC] = 500
    unit.holding[MAX_SOC] = 1000
    _battery(unit, 0)
    # Forced charging off, every day, both windows unused, targets 0.
    unit.holding.update({**dict.fromkeys(CHARGE_BLOCK, 0), CHARGE_ENABLE: 0x55})
    unit.holding[CHARGE_ENABLE + 1] = 1
    # Discharge allowed all day on both days, the second windows unused.
    for block in (WEEKDAY, WEEKEND):
        unit.holding.update(dict(zip(block, (0, 0, 24, 0, 0, 0, 0, 0), strict=True)))
    unit.holding[WEEKEND_ENABLE] = 0xAA
    return unit


# -- the arithmetic ----------------------------------------------------------


def test_the_inverter_clock_decodes_and_refuses_a_non_date() -> None:
    from sungrow_modbus.clock import decode as inverter_clock

    assert inverter_clock([2026, 10, 31, 14, 5, 9]) == datetime(2026, 10, 31, 14, 5, 9)  # noqa: DTZ001
    assert inverter_clock([2026, 13, 31, 14, 5, 9]) is None
    assert inverter_clock([2026, 10]) is None


def test_a_window_around_now_never_crosses_midnight() -> None:
    assert window_around(datetime(2026, 10, 31, 14, 0), 5, 20) == (13, 55, 14, 20)  # noqa: DTZ001
    assert window_around(datetime(2026, 10, 31, 0, 2), 5, 20) is None  # noqa: DTZ001
    assert window_around(datetime(2026, 10, 31, 23, 50), 5, 20) is None  # noqa: DTZ001


@pytest.mark.parametrize("hour", range(24))
def test_a_window_away_never_holds_now(hour: int) -> None:
    start_hour, start_minute, end_hour, end_minute = window_away(
        datetime(2026, 10, 31, hour, 30)  # noqa: DTZ001
    )
    now = hour * 60 + 30
    assert not start_hour * 60 + start_minute <= now < end_hour * 60 + end_minute


# -- leave ---------------------------------------------------------------------


async def test_without_leave_neither_schedule_is_read_or_written(
    house: MockModbusUnit,
) -> None:
    writes: list[int] = []
    house.on_write(lambda event: writes.append(event.address))
    run = await _run(house)

    snapshotted = set(run.snapshot.raw)
    assert not snapshotted & {p.field for p in (*CHARGE_WINDOW, *DISCHARGE_WINDOW)}
    assert await run._charge_window_effect() == []
    assert await run._discharge_window_effect() == []
    assert not set(writes) & {*CHARGE_BLOCK, *WEEKDAY, *WEEKEND}


# -- the forced-charging window --------------------------------------------------


@pytest.fixture
def charges(house: MockModbusUnit) -> MockModbusUnit:
    """Charge at 2 kW while the forced-charging enable holds 0xAA."""

    def obey(event: Any) -> None:
        if event.address == CHARGE_ENABLE:
            _battery(house, -2000 if event.values[0] == 0xAA else 0)

    house.on_write(obey)
    return house


async def test_an_inverter_without_a_battery_gets_no_charge_window(
    house: MockModbusUnit,
) -> None:
    """A slave's schedule answers and its level reads 0: nothing to charge."""
    house.input[SOC] = 0
    house.input[13019] = 0  # input 13020, the battery's voltage
    writes: list[int] = []
    house.on_write(lambda event: writes.append(event.address))
    run = await _run(house, charge_window=True, allow_dark=True)
    writes.clear()

    assert await run._effects() == []
    assert not set(writes) & set(CHARGE_BLOCK)
    assert any(note.startswith("no battery check") for note in run.unestablished)


async def test_a_charge_window_around_now_starts_a_charge_and_goes_back(
    charges: MockModbusUnit,
) -> None:
    before = {address: charges.holding[address] for address in CHARGE_BLOCK}
    order: list[int] = []
    charges.on_write(lambda event: order.append(event.address))
    run = await _run(charges, charge_window=True)

    [result] = await run._charge_window_effect()
    restored = await run.async_restore()

    assert result.verdict == CONFIRMED
    assert run.conditions["inverter_clock"] == "2026-10-31T14:00:00"
    # The enable last on the way in, so nothing charges on a half-written window.
    written = [address for address in order if address in CHARGE_BLOCK]
    assert written.index(CHARGE_ENABLE) == len(set(written)) - 1
    assert all(row.restored for row in restored)
    assert {address: charges.holding[address] for address in CHARGE_BLOCK} == before


async def test_the_window_brackets_now_on_the_inverters_clock(
    charges: MockModbusUnit,
) -> None:
    seen: dict[int, int] = {}
    charges.on_write(lambda event: seen.update({event.address: event.values[0]}))
    run = await _run(charges, charge_window=True)

    await run._charge_window_effect()

    # 13:55-14:20, every day, to 60 % from 50 %.
    assert [seen[address] for address in range(33208, 33214)] == [1, 13, 55, 14, 20, 60]


async def test_the_owners_own_schedule_is_never_overwritten(
    charges: MockModbusUnit,
) -> None:
    charges.holding[CHARGE_ENABLE] = 0xAA
    writes: list[int] = []
    charges.on_write(lambda event: writes.append(event.address))
    run = await _run(charges, charge_window=True)

    assert await run._charge_window_effect() == []
    assert not set(writes) & set(CHARGE_BLOCK)
    assert any("owner's forced-charging schedule is on" in n for n in run.unestablished)


async def test_a_days_word_held_at_every_day_is_only_given_back_its_own(
    charges: MockModbusUnit,
) -> None:
    days: list[tuple[int, list[int]]] = []
    charges.on_write(
        lambda event: (
            days.append((event.function_code, list(event.values)))
            if event.address == CHARGE_ENABLE + 1
            else None
        )
    )
    run = await _run(charges, charge_window=True)

    [result] = await run._charge_window_effect()

    assert result.verdict == CONFIRMED
    assert days == [(0x06, [1])]
    assert run.conditions["forced_charging_days_write"] == {"word": 1, "0x06": "taken"}


async def test_an_sh_t_refusing_0x06_on_the_days_still_opens_a_window(
    charges: MockModbusUnit,
) -> None:
    """Mike Grant's SH15T on P067: 33209 refused 0x06 in 31 of 31 runs (#786).

    The check stopped there and never wrote a time. With the days already at
    every day, the window is written without them, and 0x10 is asked too.
    """
    before = {address: charges.holding[address] for address in CHARGE_BLOCK}
    write_register = charges.write_register

    async def pearl(address: int, value: int) -> None:
        if address == CHARGE_ENABLE + 1:
            raise ServerDeviceFailureError(message="Modbus Exception 0x04")
        await write_register(address, value)

    charges.write_register = pearl  # type: ignore[method-assign]
    run = await _run(charges, charge_window=True)

    [result] = await run._charge_window_effect()
    restored = await run.async_restore()

    assert result.verdict == CONFIRMED
    answers = run.conditions["forced_charging_days_write"]
    assert answers["0x06"].startswith("refused: ServerDeviceFailureError")
    assert answers["0x10"] == "taken"
    assert all(row.restored for row in restored)
    assert {address: charges.holding[address] for address in CHARGE_BLOCK} == before


async def test_a_schedule_refusing_both_function_codes_gets_no_time_written(
    charges: MockModbusUnit,
) -> None:
    """Mike Grant's SH15T on P067 on 0.1.65 (#786): 33209 refused 0x06 and 0x10.

    The check went on to write the start hour, 33210, which was refused too,
    and so was the restore's original: outcome 5 on a register that most likely
    never moved. Refused by both, nothing more of the schedule is written.
    """
    write_register = charges.write_register
    write_registers = charges.write_registers

    async def pearl(address: int, value: int) -> None:
        if address in CHARGE_BLOCK:
            raise ServerDeviceFailureError(message="Modbus Exception 0x04")
        await write_register(address, value)

    async def pearl_block(address: int, values: list[int]) -> None:
        if address in CHARGE_BLOCK:
            raise ServerDeviceFailureError(message="Modbus Exception 0x04")
        await write_registers(address, values)

    charges.write_register = pearl  # type: ignore[method-assign]
    charges.write_registers = pearl_block  # type: ignore[method-assign]
    run = await _run(charges, charge_window=True)

    [result] = await run._charge_window_effect()
    restored = await run.async_restore()

    answers = run.conditions["forced_charging_days_write"]
    assert answers["0x06"].startswith("refused")
    assert answers["0x10"].startswith("refused")
    # The device's answer over a cable, so the check is settled; through a
    # dongle it is a try, and three of them end the wait.
    assert result.verdict == (REFUSED if run.direct is True else INCONCLUSIVE)
    assert "refused their own word" in (result.detail or "")
    assert not [row for row in restored if not row.restored]


async def test_a_days_word_of_weekdays_is_written_every_day_and_put_back(
    charges: MockModbusUnit,
) -> None:
    charges.holding[CHARGE_ENABLE + 1] = 0
    seen: dict[int, int] = {}
    charges.on_write(lambda event: seen.update({event.address: event.values[0]}))
    run = await _run(charges, charge_window=True)

    [result] = await run._charge_window_effect()
    await run.async_restore()

    assert result.verdict == CONFIRMED
    assert seen[CHARGE_ENABLE + 1] == 0  # the restore's word, after the window's 1
    assert "forced_charging_days_write" not in run.conditions
    assert charges.holding[CHARGE_ENABLE + 1] == 0


async def test_a_window_that_starts_nothing_is_no_effect(house: MockModbusUnit) -> None:
    run = await _run(house, charge_window=True)

    [result] = await run._charge_window_effect()

    assert result.verdict != CONFIRMED
    assert "did not start" in (result.detail or "")


async def test_a_window_that_starts_nothing_on_an_inverter_not_running_settles_nothing(
    house: MockModbusUnit,
) -> None:
    """Fallen back to Starting mid-run (an update): "did not start" says nothing."""
    house.on_write(lambda _event: house.input.update({12999: 0x0020}))
    run = await _run(house, charge_window=True)

    [result] = await run._charge_window_effect()

    assert result.verdict not in (CONFIRMED, NO_EFFECT)
    assert "not seen running: its state was Starting" in (result.detail or "")


async def test_a_battery_already_charging_is_not_measured(
    house: MockModbusUnit,
) -> None:
    """Charging at its ceiling from PV, a window has nothing left to start.

    The maintainer's SH10RT on 2026-11-09: 2747 W before, 2759 W during,
    which read as "nothing measurable happened" and was kept as answered.
    """
    _battery(house, -2700)
    run = await _run(house, charge_window=True)

    [result] = await run._charge_window_effect()

    assert result.verdict not in (CONFIRMED, NO_EFFECT)
    assert result.detail == "it was already running"
    assert any("nothing to start" in note for note in run.unestablished)


async def test_a_clear_rise_confirms_a_battery_already_charging(
    house: MockModbusUnit,
) -> None:
    """A slow PV charge with room above it still shows a window starting.

    The bracket misses this one (1400 W stands only 260 W over the 1140 W
    after), and the house moved too little for drift, so it falls to the rise
    over before: 400 W, a start, although 1000 W was running already.
    """
    run = await _run(house, charge_window=True)
    measured = EffectResult(
        "forced-charging window", "battery charge power", None, "W",
        1000.0, 1400.0, 1140.0, 10.0, 10.0, 10.0, 140.0, 400.0, None, "", None,
    )  # fmt: skip

    result = run._verdict(
        measured,
        "forced-charging window",
        "battery charge power",
        setpoint=False,
        commanded=None,
        expect_stop=False,
        expect_start=True,
    )

    assert result.verdict == CONFIRMED
    assert not any("nothing to start" in note for note in run.unestablished)


# -- the discharge windows -------------------------------------------------------


@pytest.fixture
def discharges(house: MockModbusUnit) -> MockModbusUnit:
    """Discharge 1.5 kW while any window holds 14:00, nothing otherwise."""

    def obey(_event: Any) -> None:
        open_now = any(
            house.holding[block[start]] * 60 + house.holding[block[start] + 1]
            <= 14 * 60
            < house.holding[block[start] + 2] * 60 + house.holding[block[start] + 3]
            for block in (WEEKDAY, WEEKEND)
            for start in (0, 4)
        )
        _battery(house, 1500 if open_now else 0)

    _battery(house, 1500)
    house.on_write(obey)
    return house


async def test_moving_the_discharge_windows_stops_a_discharge_and_goes_back(
    discharges: MockModbusUnit,
) -> None:
    before = {a: discharges.holding[a] for a in (*WEEKDAY, WEEKEND_ENABLE, *WEEKEND)}
    run = await _run(discharges, discharge_window=True)

    [result] = await run._discharge_window_effect()
    restored = await run.async_restore()

    assert result.verdict == CONFIRMED
    assert all(row.restored for row in restored)
    after = {a: discharges.holding[a] for a in (*WEEKDAY, WEEKEND_ENABLE, *WEEKEND)}
    assert after == before


async def test_the_weekend_enable_is_never_written(discharges: MockModbusUnit) -> None:
    writes: list[int] = []
    discharges.on_write(lambda event: writes.append(event.address))
    run = await _run(discharges, discharge_window=True)

    await run._discharge_window_effect()
    await run.async_restore()

    assert WEEKEND_ENABLE not in writes
    assert set(writes) & set(WEEKDAY) and set(writes) & set(WEEKEND)


async def test_a_dropped_window_write_names_its_register_and_exception(
    discharges: MockModbusUnit,
) -> None:
    before = {a: discharges.holding[a] for a in (*WEEKDAY, *WEEKEND)}
    discharges.fail_write(WEEKDAY[2], ModbusTimeoutError("no answer in 3 s"))
    run = await _run(discharges, discharge_window=True)

    [result] = await run._discharge_window_effect()
    discharges.fail_write(WEEKDAY[2], None)
    restored = await run.async_restore()

    assert "weekday_discharge_end_1_hour (register 33153)" in str(result.detail)
    assert "ModbusTimeoutError: no answer in 3 s" in str(result.detail)
    assert all(row.restored for row in restored)
    assert {a: discharges.holding[a] for a in (*WEEKDAY, *WEEKEND)} == before


async def test_a_battery_not_discharging_is_not_written(house: MockModbusUnit) -> None:
    writes: list[int] = []
    house.on_write(lambda event: writes.append(event.address))
    run = await _run(house, discharge_window=True)

    assert await run._discharge_window_effect() == []
    assert not set(writes) & {*WEEKDAY, *WEEKEND}
    assert any("discharging 0 W" in note for note in run.unestablished)


async def test_a_battery_charging_in_the_bracket_is_not_a_window_ignored(
    house: MockModbusUnit,
) -> None:
    """At gerd's (P022) on 2026-11-21 the precheck saw 1339 W of discharge.

    It was the tail of the run's own manufactured export; by the bracket the
    battery was charging, -549.5 / -617.5 / -544 W as discharge power. The
    absolute value took that for a discharge, and the check reported the
    windows as ignored ("not supported") on a firmware where they had stopped
    a 3799 W discharge to 0 W. Charging is nothing to stop.
    """
    run = await _run(house, discharge_window=True)
    values = iter([1339.0, *[-549.5] * 10, *[-617.5] * 10, *[-544.0] * 10])

    async def sample() -> Sample:
        return Sample(
            at=run.clock.monotonic(),
            pv=1200.0,
            battery=next(values, -544.0),
            export=0.0,
            load=700.0,
            soc=17.7,
        )

    run._sample = sample  # type: ignore[method-assign]

    [result] = await run._discharge_window_effect()

    assert result.verdict != NO_EFFECT
    assert any("nothing to stop" in note for note in run.unestablished)


# -- the start bracket -----------------------------------------------------------


def _charge_script(run: CapabilityTest, *windows: list[float]) -> None:
    """Script battery charge power, window by window; positive is charging."""
    values = iter([value for window in windows for value in window])
    last = windows[-1][-1]

    async def sample() -> Sample:
        return Sample(
            at=run.clock.monotonic(),
            pv=1000.0,
            battery=-next(values, last),
            export=0.0,
            load=1000.0,
            soc=50.0,
        )

    run._sample = sample  # type: ignore[method-assign]


@pytest.mark.parametrize(
    ("before", "during", "after"),
    [(772.0, 4499.0, -245.5), (2218.0, 4399.5, 1875.0), (1216.0, 4100.0, -1912.0)],
    ids=["mkaiser-p020", "gerd-p022", "bar12-p023-dongle"],
)
async def test_a_window_above_both_neighbours_is_judged_by_its_bracket(
    house: MockModbusUnit, before: float, during: float, after: float
) -> None:
    """Three runs of 2026-11-01: the house moved after the window, not in it."""
    run = await _run(house, charge_window=True)
    _charge_script(run, [before] * 11, [during] * 10, [after] * 10)

    [result] = await run._charge_window_effect()

    assert result.verdict == CONFIRMED
    assert not any("forced-charging window" in note for note in run.unestablished)


async def test_a_window_under_its_after_neighbour_still_answers_to_drift(
    house: MockModbusUnit,
) -> None:
    """A rise the house could have made on its own proves nothing."""
    run = await _run(house, charge_window=True)
    _charge_script(run, [500.0] * 11, [2500.0] * 10, [2400.0] * 10)

    [result] = await run._charge_window_effect()

    assert result.verdict != CONFIRMED
    assert any("W different afterwards" in note for note in run.unestablished)


# -- a dongle that answers by the read's first register ------------------------


async def test_a_window_the_dongle_hides_alone_is_taken_from_its_block(
    charges: MockModbusUnit, monkeypatch: pytest.MonkeyPatch
) -> None:
    """At bar12 the restore put a window back as the zeros the dongle had shown.

    The cable held 13:25-13:50, 59 %. A read starting at 33208 or later got the
    WiNet-S's own copy, all zeros, and one starting lower the real words. Each
    lone read 0, the block and the neighbours agreeing: the block's word is the
    snapshot's, the window is checked, and the real words go back.
    """
    real = dict(zip(range(33209, 33214), (13, 25, 13, 50, 59), strict=True))
    charges.holding.update(real)
    charges.fail_read(
        6099, IllegalDataAddressError(message="0x02"), register_type="input"
    )
    through = charges.read_holding_registers

    async def by_first_register(address: int, count: int) -> list[int]:
        words = list(await through(address, count))
        if address in CHARGE_BLOCK:
            words = [
                0 if address + offset in real else word
                for offset, word in enumerate(words)
            ]
        return words

    monkeypatch.setattr(charges, "read_holding_registers", by_first_register)
    run = await _run(charges, charge_window=True)
    assert run.direct is False
    assert run.snapshot.raw["forced_charging_start_1_hour"] == 13
    assert "forced_charging_target_soc_1" in run.snapshot.from_block
    assert TWO_ANSWERS not in run.snapshot.unreadable.values()

    assert await run._charge_window_effect() != []
    restores = await run.async_restore()

    assert {address: charges.holding[address] for address in real} == real
    assert all(row.restored for row in restores)
    assert run.code != 5


async def test_a_dongle_that_agrees_with_itself_keeps_the_window_check(
    house: MockModbusUnit,
) -> None:
    house.fail_read(
        6099, IllegalDataAddressError(message="0x02"), register_type="input"
    )
    run = await _run(house, charge_window=True)
    assert run.direct is False
    assert TWO_ANSWERS not in run.snapshot.unreadable.values()
    assert all(probe.field in run.snapshot.raw for probe in CHARGE_WINDOW)
