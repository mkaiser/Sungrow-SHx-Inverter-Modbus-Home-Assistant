"""The managed wallbox's capability test, against an inverter that acts as gerd's did.

`FakeHouse` is an SH8.0RT managing an AC22E-01 with a car on it, as measured on
2026-11-14 (wiki: `gerd-wallbox-inverter-control-2026-11-14-summary.md`):

* the user current is refused (exception 0x04) outside user-defined mode,
  and under 6 A;
* switching to user-defined mode switches charging on; leaving it for fast
  charge, or fast charge for PV surplus, ends the session;
* charging on starts a session again, unless the car has fallen asleep;
* with `off_delay`, the session a mode change ends goes off only that many
  seconds later, as on 2026-11-16/17 (within 1 s to 16 s): a charging on
  written before then is overwritten;
* the car draws about 0.5 A under what it is offered, up to its own limit.
"""

from __future__ import annotations

import asyncio
from typing import Any

from modbus_connection import (
    ModbusTimeoutError,
    ServerDeviceBusyError,
    ServerDeviceFailureError,
)
import pytest

from sungrow_modbus.hybrid_inverter import ev_charger as ev
from sungrow_modbus.wallbox import capability_test as wct, managed_test as mt

from .conftest import FakeClock
from .wallbox_fakes import FakeHouse, WallboxSide


async def _run(
    house: FakeHouse, *, snapshot: bool = True, **options: Any
) -> tuple[mt.Outcome, list[str]]:
    events: list[str] = []

    async def on_snapshot(data: dict[str, Any]) -> None:
        events.append(f"snapshot writes={len(house.writes)}")

    options.setdefault("leave", True)
    run = mt.ManagedWallboxTest(
        house,
        WallboxSide(house),
        mt.Options(**options),
        clock=house.clock,
        on_snapshot=on_snapshot if snapshot else None,
    )
    return await run.async_run(), events


def _verdicts(outcome: mt.Outcome) -> dict[str, str]:
    return {step.name: step.verdict for step in outcome.steps}


# -- the straight run -------------------------------------------------------------


async def test_a_run_against_a_simulator_says_so() -> None:
    stamped, _ = await _run(FakeHouse(), leave=False, simulated=True)
    assert "simulator" in stamped.conditions["simulated"]
    plain, _ = await _run(FakeHouse(), leave=False)
    assert "simulated" not in plain.conditions


async def test_a_dry_run_reads_the_block_and_writes_nothing() -> None:
    house = FakeHouse()
    outcome, events = await _run(house, leave=False)

    assert outcome.code == 0
    assert house.writes == []
    assert events == []
    assert outcome.conditions["mode"] == "fast"
    assert outcome.conditions["user_current_a"] == 16.0
    assert outcome.conditions["dry_run"] == mt.DRY_RUN_MEANS


async def test_the_car_follows_each_user_current_and_the_house_is_put_back() -> None:
    house = FakeHouse()
    outcome, _ = await _run(house, start_stop=True)

    assert outcome.code == 0, outcome
    verdicts = _verdicts(outcome)
    for amps in (6, 8, 10):
        assert verdicts[f"user current {amps} A"] == mt.CONFIRMED
    assert verdicts["floor"] == mt.CONFIRMED
    assert verdicts["start/stop"] == mt.CONFIRMED
    assert outcome.restored
    assert house.block == house.original
    assert house.session


@pytest.mark.parametrize("floor_refused", [True, False])
async def test_only_the_inverter_is_written_and_never_under_six_amperes_kept(
    floor_refused: bool,
) -> None:
    house = FakeHouse(floor_refused=floor_refused)
    await _run(house)

    assert {address for address, _ in house.writes} <= {
        ev.CHARGING,
        ev.MODE,
        ev.USER_CURRENT,
    }
    # An inverter that takes 5 A gets 6 A as the very next write.
    floor = round(ev.MIN_AMPS / ev.AMPS_PER_COUNT)
    under = [
        index
        for index, (address, word) in enumerate(house.writes)
        if address == ev.USER_CURRENT and word < floor
    ]
    assert bool(under) is not floor_refused
    for index in under:
        assert house.writes[index + 1] == (ev.USER_CURRENT, floor)


async def test_the_mode_is_switched_before_the_first_user_current() -> None:
    """In fast charge the inverter refuses the user current."""
    house = FakeHouse()
    await _run(house)

    assert house.writes[0] == (ev.MODE, ev.USER_DEFINED)


async def test_the_snapshot_is_kept_before_the_first_write() -> None:
    house = FakeHouse()
    _, events = await _run(house)

    assert events[0] == "snapshot writes=0"


async def test_the_restore_writes_the_current_before_leaving_user_defined_mode() -> (
    None
):
    """Then the mode, which ends the session, then charging on."""
    house = FakeHouse()
    run = mt.ManagedWallboxTest(
        house,
        WallboxSide(house),
        mt.Options(leave=True, floor=False),
        clock=FakeClock(),
    )

    async def keep(_data: dict[str, Any]) -> None:
        return None

    run._on_snapshot = keep
    await run.async_run()

    tail = house.writes[-3:]
    assert tail == [
        (ev.USER_CURRENT, 160),
        (ev.MODE, ev.FAST),
        (ev.CHARGING, ev.ON),
    ]
    assert house.session


async def test_a_house_already_in_user_defined_mode_keeps_it() -> None:
    house = FakeHouse(mode=ev.USER_DEFINED, user_current=100)
    outcome, _ = await _run(house)

    assert outcome.code == 0
    assert (ev.MODE, ev.USER_DEFINED) not in house.writes
    assert house.block == house.original


# -- what the car and the inverter can say -----------------------------------------


async def test_a_car_that_takes_less_is_its_own_limit() -> None:
    house = FakeHouse(car_max_a=7.0)
    outcome, _ = await _run(house)

    verdicts = _verdicts(outcome)
    assert verdicts["user current 6 A"] == mt.CONFIRMED
    assert verdicts["user current 10 A"] == mt.CAR_LIMIT
    assert outcome.code == 3
    assert house.block == house.original


async def test_an_inverter_that_takes_five_amperes_gets_six_back_at_once() -> None:
    house = FakeHouse(floor_refused=False)
    outcome, _ = await _run(house, current=False)

    assert _verdicts(outcome)["floor"] == mt.TAKEN
    assert house.writes[house.writes.index((ev.USER_CURRENT, 50)) + 1] == (
        ev.USER_CURRENT,
        60,
    )
    assert house.block == house.original


# -- a busy dongle's answer is not a refusal ---------------------------------------


class BusyOnce(FakeHouse):
    """A WiNet-S other clients poll: the first write of each word answers 0x06."""

    def __init__(self, **kwargs: Any) -> None:
        """Remember which words were already refused once."""
        super().__init__(**kwargs)
        self.busy_for: set[tuple[int, int]] = set()

    async def write(self, address: int, word: int) -> None:
        """Answer busy once per word, then as gerd's inverter."""
        if (address, word) not in self.busy_for:
            self.busy_for.add((address, word))
            raise ServerDeviceBusyError(message="server device busy")
        await super().write(address, word)


async def test_a_busy_answer_is_asked_again_and_the_car_still_follows() -> None:
    house = BusyOnce()
    outcome, _ = await _run(house, floor=False)

    verdicts = _verdicts(outcome)
    for amps in (6, 8, 10):
        assert verdicts[f"user current {amps} A"] == mt.CONFIRMED
    assert outcome.code == 0, outcome
    assert house.block == house.original


class BusyForTheFloor(FakeHouse):
    """A dongle that answers 0x06 to every 5 A write, and every read between."""

    async def write(self, address: int, word: int) -> None:
        """Answer busy to the offer under the floor, each time."""
        if address == ev.USER_CURRENT and word < 60:
            raise ServerDeviceBusyError(message="server device busy")
        await super().write(address, word)


async def test_a_word_answered_busy_every_time_is_not_a_refusal() -> None:
    """Three busy answers were believed, and the floor read as confirmed for good."""
    outcome, _ = await _run(BusyForTheFloor(), current=False)

    assert _verdicts(outcome)["floor"] == mt.INCONCLUSIVE


class RefusesThenFallsSilent(FakeHouse):
    """5 A answers 0x04, and the read after it times out: nothing is settled."""

    def __init__(self, **kwargs: Any) -> None:
        """Start with the link answering."""
        super().__init__(**kwargs)
        self.silent = False

    async def write(self, address: int, word: int) -> None:
        """Fall silent for one read after the floor's refusal."""
        try:
            await super().write(address, word)
        except ServerDeviceFailureError:
            self.silent = word < 60
            raise

    async def read(self, address: int, count: int) -> list[int]:
        """Time out once, straight after the refusal."""
        if self.silent:
            self.silent = False
            raise ModbusTimeoutError("no answer")
        return await super().read(address, count)


async def test_a_refusal_whose_read_fails_does_not_confirm_the_floor() -> None:
    house = RefusesThenFallsSilent()
    outcome, _ = await _run(house, current=False)

    assert _verdicts(outcome)["floor"] == mt.INCONCLUSIVE
    assert outcome.code == 3
    assert house.block == house.original


async def test_the_floor_is_confirmed_only_after_every_ask_was_refused() -> None:
    house = FakeHouse()
    outcome, _ = await _run(house, current=False)

    step = next(step for step in outcome.steps if step.name == "floor")
    assert step.verdict == mt.CONFIRMED
    assert f"refused {mt.ASKS} times" in step.detail


async def test_the_cap_never_goes_above_the_rating() -> None:
    house = FakeHouse(rated=80)
    outcome, _ = await _run(house, max_amps=32.0, floor=False)

    assert outcome.conditions["cap_a"] == 8.0
    offered = [row["offered_a"] for row in outcome.conditions["user_current"]]
    assert offered == [6.0, 8.0]


# -- when it cannot run -------------------------------------------------------------


async def test_without_a_car_charging_nothing_is_written() -> None:
    house = FakeHouse(charging=False)
    outcome, _ = await _run(house)

    assert outcome.code == 2
    assert house.writes == []


async def test_an_inverter_that_names_no_mode_manages_no_wallbox() -> None:
    house = FakeHouse(mode=0)
    outcome, _ = await _run(house)

    assert outcome.code == 2
    assert house.writes == []


async def test_a_charger_port_off_is_no_wallbox_to_write_for() -> None:
    """Off couples nothing, though the mode reads a named code.

    Wiki: register-33539.
    """
    house = FakeHouse()
    house.block[ev.ACCESS_PORT] = ev.ACCESS_OFF
    outcome, _ = await _run(house)

    assert outcome.code == 2
    assert "Off" in outcome.conditions["guard"]
    assert house.writes == []


async def test_without_a_snapshot_callback_nothing_is_written() -> None:
    house = FakeHouse()
    outcome, _ = await _run(house, snapshot=False)

    assert outcome.code == 2
    assert house.writes == []


# -- the restore ---------------------------------------------------------------------


async def test_a_car_asleep_after_the_stop_leaves_the_house_changed() -> None:
    """A 7-minute stop needed a replug at gerd's: code 5, and what to do on site."""
    house = FakeHouse(sleeps_after_stop=True)
    outcome, _ = await _run(house, current=False, floor=False, start_stop=True)

    assert _verdicts(outcome)["start/stop"] == mt.INCONCLUSIVE
    assert outcome.code == 5
    assert not outcome.restored
    assert outcome.conditions["on_site"] == mt.ON_SITE
    # The registers are back; the car is what is not.
    assert house.block == house.original


async def test_a_lost_link_mid_run_is_still_put_back() -> None:
    house = FakeHouse(lose_inverter_after=2)
    calls = {"n": 0}
    real = house.write

    async def write(address: int, word: int) -> None:
        calls["n"] += 1
        if calls["n"] == 3:
            raise ModbusTimeoutError("the link dropped")
        house.lose_inverter_after = None
        await real(address, word)

    house.write = write  # type: ignore[method-assign]
    outcome, _ = await _run(house)

    assert outcome.restored
    assert house.block == house.original
    assert outcome.code == 3


async def test_a_first_write_whose_answer_is_lost_is_still_put_back() -> None:
    """It landed; only the answer was lost. The restore must not be skipped.

    `written` is filled once a write returns, so a run that lost the answer
    to its very first write used to skip the restore and report restored.
    """
    house = FakeHouse()
    real = house.write
    lost = {"done": False}

    async def write(address: int, word: int) -> None:
        await real(address, word)
        if not lost["done"]:
            lost["done"] = True
            raise ModbusTimeoutError("the answer was lost")

    house.write = write  # type: ignore[method-assign]
    outcome, _ = await _run(house)

    assert house.block == house.original
    assert outcome.restored
    assert outcome.code == 3


async def test_a_stale_readback_does_not_keep_a_touched_word_in_the_house() -> None:
    """Through a WiNet-S a readback can be stale: the restore writes, unasked.

    The user current lands and loses its answer, and every read of the block
    after it still shows the house as it was. A restore that wrote only where
    the block reads changed wrote nothing, and left 6 A in the house.
    """
    house = FakeHouse()
    real_write, real_read = house.write, house.read
    lost = {"done": False}

    async def write(address: int, word: int) -> None:
        await real_write(address, word)
        if address == ev.USER_CURRENT and not lost["done"]:
            lost["done"] = True
            raise ModbusTimeoutError("the answer was lost")

    async def stale(address: int, count: int) -> list[int]:
        await real_read(address, count)  # the house still settles
        return [house.original.get(address + i, 0) for i in range(count)]

    house.write = write  # type: ignore[method-assign]
    house.read = stale  # type: ignore[method-assign]
    outcome, _ = await _run(house)

    assert lost["done"]
    assert house.block == house.original
    assert outcome.code == 3


async def test_a_restore_the_inverter_refuses_is_code_five() -> None:
    house = FakeHouse(restore_refused=True)
    outcome, _ = await _run(house, floor=False)

    assert outcome.code == 5
    assert not outcome.restored


async def test_a_cancelled_run_still_puts_the_house_back() -> None:
    house = FakeHouse()

    class SlowClock(FakeClock):
        async def sleep(self, seconds: float) -> None:
            await super().sleep(seconds)
            await asyncio.sleep(0.01)

    async def keep(_data: dict[str, Any]) -> None:
        return None

    run = mt.ManagedWallboxTest(
        house,
        WallboxSide(house),
        mt.Options(leave=True, start_stop=True),
        clock=SlowClock(),
        on_snapshot=keep,
    )
    written = asyncio.Event()
    real_write = house.write

    async def write(address: int, word: int) -> None:
        await real_write(address, word)
        written.set()

    house.write = write  # type: ignore[method-assign]
    task = asyncio.ensure_future(run.async_run())
    await written.wait()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert house.block == house.original


async def test_a_cancellation_during_the_restore_goes_on_once_it_is_done() -> None:
    """Cancelled only in its restore, the run finishes it and is then cancelled."""
    house = FakeHouse()

    async def keep(_data: dict[str, Any]) -> None:
        return None

    run = mt.ManagedWallboxTest(
        house,
        WallboxSide(house),
        mt.Options(leave=True, start_stop=True),
        clock=FakeClock(),
        on_snapshot=keep,
    )
    started = asyncio.Event()
    restore = run.async_restore

    async def slow_restore() -> None:
        started.set()
        await asyncio.sleep(0.01)
        await restore()

    run.async_restore = slow_restore  # type: ignore[method-assign]
    task = asyncio.ensure_future(run.async_run())
    await started.wait()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert house.block == house.original


@pytest.mark.parametrize("delay", [1.0, 16.0])
async def test_the_restore_waits_for_a_mode_change_to_end_the_session(
    delay: float,
) -> None:
    """gerd's, 2026-11-16: a restore that read at once saw the house back.

    The inverter ended the session 28 s later. Waiting `MODE_SETTLE` after the
    mode, the restore sees the word off and writes charging on after it.
    """
    house = FakeHouse(off_delay=delay)
    outcome, _ = await _run(house, floor=False)

    assert outcome.code == 0, outcome
    assert outcome.restored
    assert house.pending_off is None
    assert house.session
    assert house.block == house.original
    mode_back = house.writes.index((ev.MODE, ev.FAST))
    assert (ev.CHARGING, ev.ON) in house.writes[mode_back + 1 :]


async def test_a_session_that_ends_after_the_restore_read_is_started_again() -> None:
    """An off later than the settle wait is caught by watching the car."""
    house = FakeHouse(off_delay=mt.MODE_SETTLE + 10.0)
    outcome, _ = await _run(house, floor=False)

    assert outcome.restored
    assert house.session
    assert house.block == house.original
    assert house.writes[-1] == (ev.CHARGING, ev.ON)


async def test_a_car_unplugged_during_the_run_is_no_house_left_changed() -> None:
    """Nothing is left to charge: the block is back, so no alarm and no waiting."""

    class Unplugging(FakeHouse):
        async def write(self, address: int, word: int) -> None:
            await super().write(address, word)
            self.unplugged = True
            self.session = False

    class Side(WallboxSide):
        async def read(self, space: str, address: int, count: int) -> list[int]:
            if address == wct.PILOT:
                return [1190 if getattr(self.house, "unplugged", False) else 594]
            return await super().read(space, address, count)

    async def keep(_data: dict[str, Any]) -> None:
        return None

    house = Unplugging()
    outcome = await mt.ManagedWallboxTest(
        house,
        Side(house),
        mt.Options(leave=True),
        clock=house.clock,
        on_snapshot=keep,
    ).async_run()

    assert outcome.restored
    assert outcome.code != 5
    assert outcome.conditions["car_unplugged"] is True
    assert house.block == house.original


async def test_a_write_the_store_stopped_is_not_put_back() -> None:
    """The save before the first write fails: nothing sent, nothing to undo."""
    house = FakeHouse()
    saves = 0

    async def fails_second(_data: dict[str, Any]) -> None:
        nonlocal saves
        saves += 1
        if saves > 1:
            raise OSError("disk full")

    run = mt.ManagedWallboxTest(
        house,
        WallboxSide(house),
        mt.Options(leave=True),
        clock=house.clock,
        on_snapshot=fails_second,
    )
    await run.async_run()

    assert saves == 2
    assert house.writes == []
    assert not run.touched
