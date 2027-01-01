"""The forced startup check: register 13017, only from low-SoC standby.

The mock unit stores words and has no behaviour, so the inverter's answer to
0xAA and 0x55 -- waking and going back to standby, as watched at bar12 on
P023 -- is modelled here by the running-state read, from the word 13017 holds.
"""

from __future__ import annotations

from typing import Any

from modbus_connection import IllegalDataValueError, ModbusConnectionError
from modbus_connection.mock import MockModbusUnit
import pytest

from sungrow_modbus import SungrowInverter
from sungrow_modbus.addresses import field_address
from sungrow_modbus.capability_test import CapabilityTest, Options
from sungrow_modbus.capability_test.probes import (
    FORCED_STARTUP,
    FORCED_STARTUP_OFF,
    FORCED_STARTUP_ON,
    FORCED_STARTUP_WAKE,
)
from sungrow_modbus.capability_test.verdicts import (
    CONFIRMED,
    INCONCLUSIVE,
    NO_EFFECT,
    REFUSED,
    SKIPPED,
)

from .conftest import FakeClock

STANDBY = 0x0008
RUNNING = 0x0040
STARTING = 0x0020


def _set(unit: MockModbusUnit, field: str, *words: int) -> None:
    where = field_address(field)
    table = unit.holding if where.space == "holding" else unit.input
    for offset, word in enumerate(words):
        table[where.address + offset] = word


@pytest.fixture
def asleep(sungrow_unit: MockModbusUnit) -> MockModbusUnit:
    """Return an inverter in low-SoC standby at night, battery at its 7 % minimum."""
    _set(sungrow_unit, "running_state_raw", STANDBY)
    _set(sungrow_unit, "battery_min_soc", 70)
    _set(sungrow_unit, "battery_level", 70)
    _set(sungrow_unit, "total_dc_power", 0, 0)
    _set(sungrow_unit, FORCED_STARTUP.field, 0)
    return sungrow_unit


async def _run(
    unit: MockModbusUnit,
    *,
    wakes: bool = True,
    dry_run: bool = False,
    starting_after: float = 0.0,
) -> tuple[Any, Any]:
    inverter = SungrowInverter(unit)
    await inverter.async_update()
    run = CapabilityTest(
        inverter,
        options=Options(forced_startup=True, dry_run=dry_run),
        clock=FakeClock(),
    )
    address = field_address(FORCED_STARTUP.field).address
    polls = {"awake": 0}
    written: list[float] = []

    async def running_word() -> int:
        if wakes and unit.holding.get(address) == FORCED_STARTUP_ON:
            written.append(run.clock.monotonic())
            if written[-1] - written[0] < starting_after:
                return STANDBY
            polls["awake"] += 1
            return STARTING if polls["awake"] < 3 else RUNNING
        polls["awake"] = 0
        return STANDBY

    run._running_word = running_word  # type: ignore[method-assign]
    return run, await run.async_run()


async def test_a_sleeping_inverter_wakes_sleeps_again_and_is_put_back(
    asleep: MockModbusUnit,
) -> None:
    run, outcome = await _run(asleep)

    (effect,) = outcome.effects
    assert effect.check == "forced startup under low SoC"
    assert effect.verdict == CONFIRMED
    assert "running after" in str(effect.detail)
    assert "back in standby" in str(effect.detail)
    assert effect.before == STANDBY
    assert effect.during == RUNNING
    assert outcome.probes == ()
    assert outcome.restart is None
    (restored,) = outcome.restores
    assert restored.restored
    # The factory 0 is refused by the register, so its equivalent goes back.
    address = field_address(FORCED_STARTUP.field).address
    assert asleep.holding[address] == FORCED_STARTUP_OFF
    assert "0x0000" in str(restored.detail)
    assert outcome.code == 0, run.conditions


async def test_a_word_the_register_takes_is_put_back_as_found(
    asleep: MockModbusUnit,
) -> None:
    _set(asleep, FORCED_STARTUP.field, FORCED_STARTUP_OFF)
    _run_result = await _run(asleep)
    (restored,) = _run_result[1].restores
    assert restored.restored
    assert "refused by the register" not in str(restored.detail)
    address = field_address(FORCED_STARTUP.field).address
    assert asleep.holding[address] == FORCED_STARTUP_OFF


async def test_a_wake_of_eleven_minutes_is_waited_for(asleep: MockModbusUnit) -> None:
    """The maintainer's SH10RT left standby 664 s after 0xAA, 2026-12-18."""
    _run_obj, outcome = await _run(asleep, starting_after=664.0)

    (effect,) = outcome.effects
    assert effect.verdict == CONFIRMED, effect.detail
    assert "left standby after 664 s" in str(effect.detail)


async def test_a_refused_sleep_still_counts_the_whole_wake(
    asleep: MockModbusUnit, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The seconds it took to leave standby were left out of the figure."""
    write = CapabilityTest._write

    async def refuse_off(self: Any, probe: Any, value: Any) -> str | None:
        if value == FORCED_STARTUP_OFF:
            return REFUSED
        return await write(self, probe, value)

    monkeypatch.setattr(CapabilityTest, "_write", refuse_off)
    _run_obj, outcome = await _run(asleep, starting_after=664.0)

    (effect,) = outcome.effects
    assert effect.verdict == INCONCLUSIVE
    assert effect.delta is not None
    assert effect.delta > 664


async def test_an_inverter_that_never_wakes_is_reported_as_no_effect(
    asleep: MockModbusUnit,
) -> None:
    run, outcome = await _run(asleep, wakes=False)

    (effect,) = outcome.effects
    assert effect.verdict == NO_EFFECT
    # One wake deadline, not one for Starting and another for Running.
    assert run.clock.now < FORCED_STARTUP_WAKE + 60
    address = field_address(FORCED_STARTUP.field).address
    assert asleep.holding[address] == FORCED_STARTUP_OFF


async def test_a_wake_watched_through_lost_reads_is_inconclusive(
    asleep: MockModbusUnit,
) -> None:
    """No running state read is not "still in standby": it saw nothing.

    `NO_EFFECT` counts as established, so a lost link read as one would
    record that 13017 wakes nothing and never ask again.
    """
    inverter = SungrowInverter(asleep)
    await inverter.async_update()
    run = CapabilityTest(
        inverter, options=Options(forced_startup=True), clock=FakeClock()
    )

    async def lost() -> None:
        return None

    run._running_word = lost  # type: ignore[method-assign]
    outcome = await run.async_run()

    (effect,) = outcome.effects
    assert effect.verdict == INCONCLUSIVE
    assert "no running state read" in str(effect.detail)


async def test_a_wake_last_read_in_its_first_seconds_is_inconclusive(
    asleep: MockModbusUnit,
) -> None:
    """Standby once, then twenty minutes of lost reads: its end went unread."""
    inverter = SungrowInverter(asleep)
    await inverter.async_update()
    run = CapabilityTest(
        inverter, options=Options(forced_startup=True), clock=FakeClock()
    )
    reads: list[int] = []

    async def once_then_lost() -> int | None:
        reads.append(1)
        # The check's own read before the write, and one after it.
        return STANDBY if len(reads) <= 2 else None

    run._running_word = once_then_lost  # type: ignore[method-assign]
    outcome = await run.async_run()

    (effect,) = outcome.effects
    assert effect.verdict == INCONCLUSIVE
    assert "in standby when last read" in str(effect.detail)


async def test_a_lost_wake_write_is_inconclusive(asleep: MockModbusUnit) -> None:
    """A write whose answer was lost may have landed: no verdict either way."""
    address = field_address(FORCED_STARTUP.field).address
    asleep.fail_write(address, ModbusConnectionError("the answer was lost"))
    _run_obj, outcome = await _run(asleep)

    (effect,) = outcome.effects
    assert effect.verdict == INCONCLUSIVE


async def test_a_refused_wake_write_over_a_cable_is_a_refusal(
    asleep: MockModbusUnit,
) -> None:
    address = field_address(FORCED_STARTUP.field).address
    asleep.fail_write(address, IllegalDataValueError(message="refused"))
    _run_obj, outcome = await _run(asleep)

    (effect,) = outcome.effects
    assert effect.verdict == REFUSED


async def test_a_dry_run_writes_nothing_and_waits_for_no_wake(
    asleep: MockModbusUnit,
) -> None:
    run, outcome = await _run(asleep, dry_run=True)

    (effect,) = outcome.effects
    assert effect.verdict == SKIPPED
    assert run.clock.now < 60
    assert asleep.holding[field_address(FORCED_STARTUP.field).address] == 0


@pytest.mark.parametrize(
    ("field", "words", "said"),
    [
        ("running_state_raw", (RUNNING,), "rather than standby"),
        ("battery_level", (500,), "above its"),
        ("total_dc_power", (3000, 0), "W of PV"),
    ],
)
async def test_anything_but_low_soc_standby_is_refused_before_a_write(
    asleep: MockModbusUnit, field: str, words: tuple[int, ...], said: str
) -> None:
    _set(asleep, field, *words)
    before = dict(asleep.holding)

    run, outcome = await _run(asleep)

    assert outcome.code == 2
    assert said in run.conditions["refused"]
    assert outcome.effects == ()
    assert asleep.holding == before


async def test_a_register_the_run_never_changed_is_left_holding_its_zero(
    asleep: MockModbusUnit,
) -> None:
    """A refused 0xAA leaves the factory 0, and 0x55 would be a needless write."""
    address = field_address(FORCED_STARTUP.field).address

    asleep.fail_write(address, IllegalDataValueError(message="refused"))
    _run_unused, outcome = await _run(asleep)

    (restored,) = outcome.restores
    assert restored.restored
    assert restored.attempts == 0
    assert asleep.holding[address] == 0
