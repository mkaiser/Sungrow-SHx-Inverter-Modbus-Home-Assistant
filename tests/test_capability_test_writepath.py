"""The write-path checks: no-op writes, window 2, upper bounds, EMS options.

Each writes only what cannot change how the house runs, and puts the word
back. The mock inverter takes every write by default; a refusal is the real
exception type (`IllegalDataValueError`, 0x03), never a bare `ModbusError`,
because a refusal and a lost link are different answers.
"""

from __future__ import annotations

from typing import Any

from modbus_connection import IllegalDataValueError, ModbusTimeoutError
from modbus_connection.mock import MockModbusUnit
import pytest

from sungrow_modbus import SungrowInverter
from sungrow_modbus.capability_test import CapabilityTest, Options, ledger
from sungrow_modbus.capability_test.coverage import (
    CHECK_REVISIONS,
    EFFECT_FIELDS,
    WRITE_PATH_CHECKS,
)
from sungrow_modbus.capability_test.probes import bound_check, bounded_probes
from sungrow_modbus.capability_test.verdicts import (
    CLAMPED,
    CONFIRMED,
    DONGLE_REFUSAL,
    INCONCLUSIVE,
    NO_EFFECT,
    REFUSED,
    UNCURABLE,
)
from sungrow_modbus.capability_test.writepath import EMS_CHECK, WINDOW_2_CHECK

from .conftest import FakeClock

#: Protocol addresses, one below the registers.
SOC = 13022  # input 13023, 0.1 %
MIN_SOC = 13058  # holding 13059, 0.1 %
MAX_SOC = 13057  # holding 13058, 0.1 %
EMS = 13049  # holding 13050
LOAD_MODE = 13001  # holding 13002
LOAD_ENABLE = 13010  # holding 13011
BACKUP = 13074  # holding 13075
CHARGE_ENABLE = 33207  # holding 33208
CHARGE_BLOCK = range(33207, 33219)  # holding 33208-33219
WINDOW_2 = range(33208, 33219)  # days, window 1, window 2, targets
WEEKEND_ENABLE = 33178  # holding 33179


@pytest.fixture
def house(sungrow_unit: MockModbusUnit) -> MockModbusUnit:
    """Return an SH10RT at 70 %, in self-consumption, the schedule off."""
    unit = sungrow_unit
    unit.input[SOC] = 700
    unit.holding[MIN_SOC] = 100
    unit.holding[MAX_SOC] = 1000
    unit.holding[EMS] = 0
    unit.holding[LOAD_MODE] = 3
    unit.holding[LOAD_ENABLE] = 0x55
    unit.holding[BACKUP] = 0x55
    unit.holding.update({**dict.fromkeys(CHARGE_BLOCK, 0), CHARGE_ENABLE: 0x55})
    unit.holding[WEEKEND_ENABLE] = 0xAA
    return unit


async def _run(unit: MockModbusUnit, **options: Any) -> CapabilityTest:
    inverter = SungrowInverter(unit)
    await inverter.async_update()
    run = CapabilityTest(inverter, options=Options(**options), clock=FakeClock())
    run._plan_budget()
    await run._preflight()
    return run


def _refuse(unit: MockModbusUnit, address: int, when: Any = lambda _w: True) -> None:
    """Make one register answer 0x04 to the words `when` picks, keeping its word.

    The mock stores a word before its hooks run, so a refusal puts the word
    it held back first.
    """
    held = {"word": unit.holding[address]}

    def check(event: Any) -> None:
        if event.address != address:
            return
        if when(event.values[0]):
            unit.holding[address] = held["word"]
            raise IllegalDataValueError(message="refused")
        held["word"] = event.values[0]

    unit.on_write(check)


def _lose_answer(
    unit: MockModbusUnit, address: int, when: Any = lambda _w: True
) -> None:
    """Let the words `when` picks land in one register, and lose the answer.

    The mock stores a word before its hooks run, so this is a write that
    changed the register while the run heard only a timeout.
    """

    def lose(event: Any) -> None:
        if event.address == address and when(event.values[0]):
            raise ModbusTimeoutError("no answer")

    unit.on_write(lose)


def _by_check(rows: list[Any]) -> dict[str, Any]:
    return {row.check: row for row in rows}


# -- the tables ----------------------------------------------------------------


def test_every_write_path_check_is_counted_and_awaited() -> None:
    """Named in the coverage, revised, and waited for by auto repeat."""
    assert set(WRITE_PATH_CHECKS) <= set(EFFECT_FIELDS)
    assert set(WRITE_PATH_CHECKS) <= set(CHECK_REVISIONS)
    assert set(WRITE_PATH_CHECKS) <= set(ledger.NEEDS)
    for name in WRITE_PATH_CHECKS:
        assert ledger.note_check(f"{name}: not run, for a reason") == name


def test_the_backup_reserve_and_the_export_limit_are_not_bounded() -> None:
    """A reserve above 100 % needs a battery above it; 13074 has its own probe."""
    fields = {probe.field for probe in bounded_probes()}
    assert "battery_reserved_soc_for_backup" not in fields
    assert "export_power_limit" not in fields
    assert "battery_max_soc" in fields


# -- no-op writes ------------------------------------------------------------------


async def test_a_no_op_write_hands_every_register_its_own_word(
    house: MockModbusUnit,
) -> None:
    writes: list[tuple[int, int]] = []
    house.on_write(lambda event: writes.append((event.address, event.values[0])))
    run = await _run(house, discharge_window=True)
    rows = _by_check(await run._write_paths())
    for check in (
        "backup mode write path",
        "load control write path",
        "weekend discharge enable write path",
    ):
        assert rows[check].verdict == CONFIRMED, rows[check]
    assert (BACKUP, 0x55) in writes
    assert (LOAD_ENABLE, 0x55) in writes
    assert (LOAD_MODE, 3) in writes
    assert (WEEKEND_ENABLE, 0xAA) in writes
    assert house.holding[BACKUP] == 0x55


async def test_a_refused_no_op_is_recorded_with_its_exception(
    house: MockModbusUnit,
) -> None:
    _refuse(house, BACKUP)
    run = await _run(house)
    row = _by_check(await run._write_paths())["backup mode write path"]
    assert row.verdict == REFUSED
    assert "IllegalDataValueError" in row.detail


async def test_without_leave_the_weekend_enable_is_not_read_or_written(
    house: MockModbusUnit,
) -> None:
    writes: list[int] = []
    house.on_write(lambda event: writes.append(event.address))
    run = await _run(house)
    rows = _by_check(await run._write_paths())
    assert "weekend discharge enable write path" not in rows
    assert WEEKEND_ENABLE not in writes
    assert any(
        note.startswith("weekend discharge enable write path: not given leave")
        for note in run.unestablished
    )


# -- the second window -------------------------------------------------------------


async def test_window_2_reads_back_the_words_written_and_goes_back(
    house: MockModbusUnit,
) -> None:
    before = {address: house.holding[address] for address in CHARGE_BLOCK}
    run = await _run(house, charge_window=True)
    row = _by_check(await run._write_paths())[WINDOW_2_CHECK]
    assert row.verdict == CONFIRMED, row
    assert {address: house.holding[address] for address in CHARGE_BLOCK} == before


async def test_window_2_whose_answer_was_lost_goes_back_at_once(
    house: MockModbusUnit,
) -> None:
    """A lost answer may have landed: the word goes back before the next check."""
    before = {address: house.holding[address] for address in WINDOW_2}
    first = WINDOW_2[0]
    _lose_answer(house, first, when=lambda word: word != before[first])
    run = await _run(house, charge_window=True)
    row = _by_check(await run._write_paths())[WINDOW_2_CHECK]
    assert row.verdict != CONFIRMED, row
    assert {address: house.holding[address] for address in WINDOW_2} == before


async def test_window_2_whose_reads_were_lost_is_inconclusive(
    house: MockModbusUnit,
) -> None:
    """A lost read is not a mismatch: nothing is known about the encoding."""
    run = await _run(house, charge_window=True)
    _lose_reads(run)
    row = _by_check(await run._write_paths())[WINDOW_2_CHECK]
    assert row.verdict == INCONCLUSIVE, row
    assert "the read was lost" in row.detail


async def test_window_2_is_never_written_with_the_schedule_on(
    house: MockModbusUnit,
) -> None:
    house.holding[CHARGE_ENABLE] = 0xAA
    writes: list[int] = []
    house.on_write(lambda event: writes.append(event.address))
    run = await _run(house, charge_window=True)
    assert WINDOW_2_CHECK not in _by_check(await run._write_paths())
    assert not set(writes) & set(WINDOW_2)
    note = next(n for n in run.unestablished if n.startswith(WINDOW_2_CHECK))
    assert ledger.needs_leave({"why": note})


async def test_window_2_needs_the_charge_windows_leave(house: MockModbusUnit) -> None:
    run = await _run(house)
    assert WINDOW_2_CHECK not in _by_check(await run._write_paths())
    assert not set(run.snapshot.raw) & {"forced_charging_start_2_hour"}


async def test_window_2_through_a_dongle_is_not_read_back(
    house: MockModbusUnit,
) -> None:
    run = await _run(house, charge_window=True)
    run.direct = False
    assert WINDOW_2_CHECK not in _by_check(await run._write_paths())


# -- upper bounds ------------------------------------------------------------------


async def test_a_bound_enforced_is_a_pass(house: MockModbusUnit) -> None:
    _refuse(house, MAX_SOC, when=lambda word: word > 1000)
    run = await _run(house)
    row = _by_check(await run._write_paths())[bound_check("battery_max_soc")]
    assert row.verdict == CONFIRMED
    assert "refused 101" in row.detail
    assert house.holding[MAX_SOC] == 1000


async def test_a_bound_not_enforced_is_named_and_put_back(
    house: MockModbusUnit,
) -> None:
    run = await _run(house)
    row = _by_check(await run._write_paths())[bound_check("battery_max_soc")]
    assert row.verdict == NO_EFFECT
    assert "not enforced" in row.detail
    assert house.holding[MAX_SOC] == 1000


@pytest.mark.parametrize(("direct", "uncurable"), [(False, True), (None, False)])
async def test_a_bound_taken_through_a_dongle_is_not_asked_again(
    house: MockModbusUnit, direct: bool | None, uncurable: bool
) -> None:
    """Every later run through the dongle would take it again and say the same.

    Mike Grant's SH15T through a WiNet-S2 took 13052's bound in 24 runs. An
    unknown transport may be a cable next time, so only a known dongle's is
    noted as waiting cannot change it.
    """
    run = await _run(house)
    run.direct = direct
    row = _by_check(await run._write_paths())[bound_check("battery_max_soc")]
    assert row.verdict == INCONCLUSIVE
    assert (UNCURABLE in row.detail) is uncurable
    assert house.holding[MAX_SOC] == 1000


async def test_a_bound_whose_answer_was_lost_goes_back_at_once(
    house: MockModbusUnit,
) -> None:
    """A write above the maximum whose answer was lost may have landed.

    Left for the final restore, it would sit in the house through every
    check after it; it goes back straight away like a taken one.
    """
    _lose_answer(house, MAX_SOC, when=lambda word: word > 1000)
    run = await _run(house)
    row = _by_check(await run._write_paths())[bound_check("battery_max_soc")]
    assert row.verdict != CONFIRMED
    assert house.holding[MAX_SOC] == 1000


async def test_a_readback_probe_whose_answer_was_lost_goes_back_at_once(
    house: MockModbusUnit,
) -> None:
    """The readback walk puts back what it sent, not only what answered."""
    _lose_answer(house, MAX_SOC, when=lambda word: word != 1000)
    run = await _run(house, allow_dark=True)
    assert "battery_max_soc" in {probe.field for probe in run.plan}
    await run._readback()
    assert house.holding[MAX_SOC] == 1000


def _lose_reads(run: CapabilityTest) -> None:
    """Make every holding read after preflight time out, as a lost link does."""

    async def lost(*_args: Any, **_kwargs: Any) -> list[int]:
        raise TimeoutError("no answer")

    run.inverter.async_read_words = lost  # type: ignore[method-assign]


async def test_a_bound_whose_read_was_lost_is_inconclusive(
    house: MockModbusUnit,
) -> None:
    """A lost read is not a stored value, so not a bound left unenforced.

    `NO_EFFECT` counts as established; a timeout read as one would record
    the bound as not enforced and never ask again.
    """
    run = await _run(house)
    _lose_reads(run)
    row = _by_check(await run._write_paths())[bound_check("battery_max_soc")]
    assert row.verdict == INCONCLUSIVE
    assert "lost" in row.detail
    assert run.code == 3


async def test_a_bound_clamped_is_recorded(house: MockModbusUnit) -> None:
    def clamp(event: Any) -> None:
        if event.address == MAX_SOC and event.values[0] > 1000:
            house.holding[MAX_SOC] = 1000

    house.on_write(clamp)
    run = await _run(house)
    row = _by_check(await run._write_paths())[bound_check("battery_max_soc")]
    assert row.verdict == CLAMPED


async def test_rounding_to_the_registers_step_is_not_a_clamp(
    house: MockModbusUnit,
) -> None:
    """A stored word below the written one, still above the bound, is no clamp.

    Measured at a real house: `battery_forced_charge_discharge_power` was
    written 7374 W and read back 7370 -- the register rounding to its own
    10 W step -- against a maximum of 7274. The old rule made any readback
    below the written word a clamp, so a bound the device does **not** enforce
    was recorded as enforced; and `CLAMPED` counts as established, so the
    check was never asked again and the real behaviour stayed invisible.

    Only a stored value at or under the maximum is the device holding a line.
    """

    def round_down(event: Any) -> None:
        if event.address == MAX_SOC and event.values[0] > 1000:
            # Lower than written, and still above the 100 % maximum.
            house.holding[MAX_SOC] = 1005

    house.on_write(round_down)
    run = await _run(house)
    row = _by_check(await run._write_paths())[bound_check("battery_max_soc")]

    assert row.verdict == NO_EFFECT
    assert "not enforced" in row.detail
    assert "rounded to its own step" in row.detail
    assert house.holding[MAX_SOC] == 1000


async def test_a_bound_is_not_probed_on_a_control_left_out_as_unrestorable(
    house: MockModbusUnit,
) -> None:
    """Preflight left it out, so no check writes it, the bound's included.

    Omar's SH10T (P041) held 15000 W in 33047 above a 1450 W live ceiling;
    preflight left it out, the bound check still offered 1550 W, the write
    made it touched, and the restore then failed five times to write 15000
    back: exit 5, and a repair that could never clear.
    """
    writes: list[int] = []
    house.on_write(lambda event: writes.append(event.address))
    run = await _run(house)
    run.unrestorable["battery_max_soc"] = "the house holds a value it would refuse"

    rows = _by_check(await run._write_paths())

    assert bound_check("battery_max_soc") not in rows
    assert MAX_SOC not in writes
    assert "battery_max_soc" not in (run.snapshot.touched or [])
    assert any(
        bound_check("battery_max_soc") in note and "could not be undone" in note
        for note in run.unestablished
    )


async def test_a_no_op_write_does_not_count_as_moving_the_register(
    house: MockModbusUnit,
) -> None:
    """Each control's own word, written back, is touched and not moved."""
    run = await _run(house)
    await run._write_paths()
    assert "backup_mode_raw" in (run.snapshot.touched or [])
    assert "backup_mode_raw" not in (run.snapshot.moved or [])
    # The bound check offers a word above the maximum: that one moved.
    assert "battery_max_soc" in (run.snapshot.moved or [])


async def test_a_floor_is_raised_past_its_maximum_only_under_a_full_battery(
    house: MockModbusUnit,
) -> None:
    house.input[SOC] = 520
    writes: list[tuple[int, int]] = []
    house.on_write(lambda event: writes.append((event.address, event.values[0])))
    run = await _run(house)
    rows = _by_check(await run._write_paths())
    assert bound_check("battery_min_soc") not in rows
    assert (MIN_SOC, 510) not in writes


# -- the EMS mode ------------------------------------------------------------------


async def test_each_ems_option_is_written_once_and_put_back(
    house: MockModbusUnit,
) -> None:
    writes: list[int] = []
    house.on_write(
        lambda event: writes.append(event.values[0]) if event.address == EMS else None
    )
    run = await _run(house)
    row = _by_check(await run._write_paths())[EMS_CHECK]
    assert row.verdict == CONFIRMED
    assert writes == [2, 0, 3, 0, 4, 0]
    assert house.holding[EMS] == 0


async def test_an_ems_option_refused_is_named(house: MockModbusUnit) -> None:
    _refuse(house, EMS, when=lambda word: word == 4)
    run = await _run(house)
    row = _by_check(await run._write_paths())[EMS_CHECK]
    assert row.verdict == REFUSED
    assert run.conditions["ems_mode_options"]["4"].startswith(REFUSED)
    assert house.holding[EMS] == 0


# -- what a run does not do --------------------------------------------------------


async def test_a_dry_run_and_a_simulated_run_write_nothing_here(
    house: MockModbusUnit,
) -> None:
    for options in ({"dry_run": True}, {"simulated": True}):
        writes: list[int] = []
        house.on_write(lambda event, sink=writes: sink.append(event.address))
        run = await _run(house, **options)
        assert await run._write_paths() == []
        assert writes == []


async def test_an_established_check_is_left_out(house: MockModbusUnit) -> None:
    run = await _run(house, skip=frozenset({EMS_CHECK}))
    assert EMS_CHECK not in _by_check(await run._write_paths())


async def test_the_whole_run_restores_every_word(house: MockModbusUnit) -> None:
    before = dict(house.holding)
    inverter = SungrowInverter(house)
    await inverter.async_update()
    run = CapabilityTest(
        inverter,
        options=Options(allow_dark=True, charge_window=True, discharge_window=True),
        clock=FakeClock(),
    )
    outcome = await run.async_run()
    assert outcome.restores
    assert all(row.restored for row in outcome.restores)
    for address in (BACKUP, LOAD_ENABLE, LOAD_MODE, EMS, WEEKEND_ENABLE, MAX_SOC):
        assert house.holding[address] == before[address], address


# -- a refusal through a dongle -------------------------------------------------
#
# T-185 (Dongle refusals settle checks): a busy WiNet-S refuses writes it would
# take, so a refusal through a link not known to be a cable settles nothing.


@pytest.mark.parametrize("direct", [False, None])
async def test_a_no_op_refused_through_a_dongle_is_inconclusive(
    house: MockModbusUnit, direct: bool | None
) -> None:
    _refuse(house, BACKUP)
    run = await _run(house)
    run.direct = direct
    row = _by_check(await run._write_paths())["backup mode write path"]
    assert row.verdict == INCONCLUSIVE
    assert DONGLE_REFUSAL in row.detail


@pytest.mark.parametrize("direct", [False, None])
async def test_a_bound_refused_through_a_dongle_is_not_enforced(
    house: MockModbusUnit, direct: bool | None
) -> None:
    _refuse(house, MAX_SOC, when=lambda word: word > 1000)
    run = await _run(house)
    run.direct = direct
    row = _by_check(await run._write_paths())[bound_check("battery_max_soc")]
    assert row.verdict == INCONCLUSIVE
    assert DONGLE_REFUSAL in row.detail
    assert house.holding[MAX_SOC] == 1000


async def test_an_ems_option_refused_through_a_dongle_is_not_missing(
    house: MockModbusUnit,
) -> None:
    _refuse(house, EMS, when=lambda word: word == 4)
    run = await _run(house)
    run.direct = False
    row = _by_check(await run._write_paths())[EMS_CHECK]
    assert row.verdict == INCONCLUSIVE
    assert house.holding[EMS] == 0


async def test_a_readback_refused_through_a_dongle_is_inconclusive(
    house: MockModbusUnit,
) -> None:
    _refuse(house, MAX_SOC, when=lambda word: word != 1000)
    run = await _run(house, allow_dark=True)
    run.direct = False
    rows = {row.field: row for row in await run._readback()}
    assert rows["battery_max_soc"].verdict == INCONCLUSIVE
    assert DONGLE_REFUSAL in (rows["battery_max_soc"].detail or "")
    assert house.holding[MAX_SOC] == 1000


async def test_a_readback_refused_over_a_cable_is_the_devices_answer(
    house: MockModbusUnit,
) -> None:
    _refuse(house, MAX_SOC, when=lambda word: word != 1000)
    run = await _run(house, allow_dark=True)
    assert run.direct is True
    rows = {row.field: row for row in await run._readback()}
    assert rows["battery_max_soc"].verdict == REFUSED


# -- the feed-in ratio (13088) ---------------------------------------------------

LIMIT = 13073  # holding 13074, W
MODE = 13086  # holding 13087
RATIO = 13087  # holding 13088, 0.1 %
LIMIT_MAX = 5622  # input 5623, tens of watts


def _export(unit: MockModbusUnit, *, mode: int, limit: int, ratio: int) -> None:
    unit.holding[MODE] = mode
    unit.holding[LIMIT] = limit
    unit.holding[RATIO] = ratio
    unit.input[LIMIT_MAX] = 1000


def test_the_ratio_goes_back_before_the_limit_and_the_mode_after_both() -> None:
    """13088 may move 13074, and neither write lands while 13087 is off."""
    from sungrow_modbus.capability_test.restore import restore_order

    order = restore_order(
        [
            "export_power_limit_mode_raw",
            "export_power_limit",
            "feed_in_limitation_ratio",
        ]
    )
    assert order.index("feed_in_limitation_ratio") < order.index("export_power_limit")
    assert order[-1] == "export_power_limit_mode_raw"


async def test_the_ratio_is_written_once_and_put_back_with_the_limit(
    house: MockModbusUnit,
) -> None:
    """Over a cable with 13074's factor known: one ratio written, both back."""
    _export(house, mode=0xAA, limit=6000, ratio=600)
    writes: list[tuple[int, int]] = []
    house.on_write(lambda event: writes.append((event.address, event.values[0])))
    run = await _run(house, enable_export_limit=True)
    run.export_write_scale = 10  # the mock multiplies 13074, as B001 does

    row = _by_check(await run._feed_in_ratio_write())["feed-in ratio write"]

    assert row.verdict == CONFIRMED
    assert (RATIO, 700) in writes
    assert writes.index((RATIO, 700)) < writes.index((RATIO, 600))
    assert house.holding[RATIO] == 600
    assert house.holding[LIMIT] == 6000
    assert house.holding[MODE] == 0xAA
    assert "export_power_limit" in run.snapshot.touched


@pytest.mark.parametrize(
    ("answered", "direct", "verdict"),
    [(False, True, INCONCLUSIVE), (True, None, INCONCLUSIVE), (True, True, NO_EFFECT)],
    ids=["read lost", "a dongle's cache", "a cable"],
)
async def test_a_ratio_read_back_unchanged_is_a_finding_only_over_a_cable(
    house: MockModbusUnit, answered: bool, direct: bool | None, verdict: str
) -> None:
    """The ratio from before the write is a reading only if it was read.

    A refresh that was lost keeps the component's last values, and a dongle
    answers from its cache: both read as `NO_EFFECT`, which is kept for good.
    """
    _export(house, mode=0xAA, limit=6000, ratio=600)
    run = await _run(house, enable_export_limit=True)
    run.export_write_scale = 10
    run.direct = direct

    async def refresh(*names: str) -> bool:
        return answered  # nothing re-read: the component holds the old ratio

    run._refresh = refresh  # type: ignore[method-assign]

    row = _by_check(await run._feed_in_ratio_write())["feed-in ratio write"]

    assert row.verdict == verdict
    assert house.holding[RATIO] == 600


@pytest.mark.parametrize(
    ("back", "limit", "verdict"),
    [
        # mahagon's 5 kW inverter: 99 % of 6020 W, kept as 5950 W.
        (988, 5950, CONFIRMED),
        (990, 5960, CONFIRMED),
        # The write came to nothing.
        (1000, 6020, NO_EFFECT),
        # A share of something else.
        (822, 4950, NO_EFFECT),
    ],
)
async def test_the_ratio_is_a_share_of_the_limits_maximum_in_steps_of_10_w(
    house: MockModbusUnit, back: int, limit: int, verdict: str
) -> None:
    """The maximum (5623), not the rating; and a step of 13074 is no failure."""
    _export(house, mode=0xAA, limit=6020, ratio=1000)
    house.input[LIMIT_MAX] = 602

    def follow(event: Any) -> None:
        if event.address == RATIO and event.values[0] == 990:
            house.holding[RATIO], house.holding[LIMIT] = back, limit

    house.on_write(follow)
    run = await _run(house, enable_export_limit=True)
    run.export_write_scale = 10

    row = _by_check(await run._feed_in_ratio_write())["feed-in ratio write"]

    assert row.verdict == verdict
    assert "(5960 W would follow)" in row.detail


async def test_no_ratio_is_written_without_13074s_measured_factor(
    house: MockModbusUnit,
) -> None:
    """A 13088 write may move 13074, which only a known factor puts back."""
    _export(house, mode=0xAA, limit=6000, ratio=600)
    writes: list[int] = []
    house.on_write(lambda event: writes.append(event.address))
    run = await _run(house, enable_export_limit=True)

    assert await run._feed_in_ratio_write() == []
    assert RATIO not in writes
    assert any("did not measure how the firmware" in n for n in run.unestablished)


async def test_no_ratio_is_written_where_lifting_the_mode_would_cap_export(
    house: MockModbusUnit,
) -> None:
    """Limitation off with a limit under the maximum: switching it on curtails."""
    _export(house, mode=0x55, limit=6000, ratio=600)
    writes: list[int] = []
    house.on_write(lambda event: writes.append(event.address))
    run = await _run(house, enable_export_limit=True)
    run.export_write_scale = 1

    assert await run._feed_in_ratio_write() == []
    assert not {RATIO, MODE} & set(writes)


async def test_the_restore_after_the_ratio_write_puts_every_field_back(
    house: MockModbusUnit,
) -> None:
    """The restore walks 13088 first, 13074 next and reads both back."""
    _export(house, mode=0xAA, limit=6000, ratio=600)
    run = await _run(house, enable_export_limit=True)
    run.export_write_scale = 10
    await run._feed_in_ratio_write()

    restores = {row.field: row for row in await run.async_restore()}

    assert restores["feed_in_limitation_ratio"].restored
    assert restores["export_power_limit"].restored
    assert (house.holding[RATIO], house.holding[LIMIT]) == (600, 6000)
