"""The wallbox capability test, against a wallbox that can be wrong where it matters.

`FakeWallbox` is a wallbox with a car on it. It models the three things the
procedure turns on, none of which a passing mock would show:

* **The scale in dispute.** `scale` is what the output current setting really
  means per count: 0.1 A here, 0.01 A in discussion #571. A car offered less
  than 6 A stops, as it does on a real pilot signal.
* **The stale readback.** A holding read straight after a write, on the same
  session, answers another register's value (measured on 2026-10-29 over
  TLS). `read_fresh` never does.
* **Refusal and loss.** A write can come back as the real exception type
  (`ModbusExceptionError`), and a link can drop (`TimeoutError`). A bare
  `ModbusError` would not be the thing a device sends.
"""

from __future__ import annotations

import asyncio
import contextlib
import itertools
import math
from typing import Any

from modbus_connection import (
    IllegalDataValueError,
    ModbusTimeoutError,
    ServerDeviceBusyError,
    ServerDeviceFailureError,
)
import pytest

from sungrow_modbus.attempts import MAX_ATTEMPTS
from sungrow_modbus.wallbox import capability_test as wct
from sungrow_modbus.wallbox.discovery import MODEL_NAME

from .conftest import FakeClock
from .wallbox_fakes import FakeWallbox


async def _run(
    box: FakeWallbox,
    *,
    leave: bool = True,
    snapshot: bool = True,
    **options: Any,
) -> tuple[wct.Outcome, list[str]]:
    """Run the procedure; return the outcome and the order things happened in."""
    events: list[str] = []

    async def on_snapshot(data: dict[str, Any]) -> None:
        events.append(
            f"snapshot touched={list(data['touched'])} writes={len(box.writes)}"
        )

    options.setdefault("standalone", True)
    run = wct.WallboxCapabilityTest(
        box,
        wct.Options(leave=leave, **options),
        clock=FakeClock(),
        on_snapshot=on_snapshot if snapshot else None,
    )
    return await run.async_run(), events


# -- a wallbox an inverter manages ------------------------------------------------


async def test_a_wallbox_not_declared_standalone_is_never_written() -> None:
    """The default: nothing on the wallbox alone tells a managed one apart."""
    box = FakeWallbox()
    outcome, events = await _run(box, standalone=False)

    assert outcome.code == 2
    assert outcome.conditions["guard"] == wct.MANAGED_REASON
    assert box.writes == []
    assert events == []
    assert outcome.restores == ()


async def test_a_setting_another_controller_drives_is_never_written() -> None:
    """gerd, 2026-11-14: the inverter ramped 21203 with nothing written by us."""
    box = FakeWallbox(driven=True)
    outcome, _ = await _run(box)

    assert outcome.code == 2
    assert "another controller drives it" in outcome.conditions["guard"]
    assert box.writes == []


async def test_a_run_against_a_simulator_says_so() -> None:
    stamped, _ = await _run(FakeWallbox(), leave=False, simulated=True)
    assert "simulator" in stamped.conditions["simulated"]
    plain, _ = await _run(FakeWallbox(), leave=False)
    assert "simulated" not in plain.conditions


async def test_a_dry_run_records_a_setting_that_moves() -> None:
    box = FakeWallbox(driven=True)
    outcome, _ = await _run(box, leave=False, standalone=False)

    assert outcome.code == 0
    first, second = outcome.conditions["setting_moved"]
    assert second == first + 7
    assert box.writes == []


# -- the straight run -----------------------------------------------------------


async def test_the_scale_is_confirmed_and_everything_is_put_back() -> None:
    box = FakeWallbox()
    outcome, _events = await _run(box)

    assert outcome.code == 0
    assert [s.verdict for s in outcome.steps] == [wct.CONFIRMED] * 3
    assert box.holding == box.original
    assert all(row.restored for row in outcome.restores)


async def test_every_word_written_is_safe_at_either_scale() -> None:
    """The wrong reading may only offer less than meant, never ten times more."""
    box = FakeWallbox()
    await _run(box)

    out = [word for address, word in box.writes if address == wct.OUTPUT_CURRENT]
    steps = out[:-1]  # the last write is the restore
    assert steps == [60, 80, 100]
    assert max(steps) * wct.SCALE_THIS_PROJECT <= wct.DEFAULT_MAX_AMPS
    assert all(
        word * scale <= wct.DEFAULT_MAX_AMPS
        for word in steps
        for scale in (wct.SCALE_THIS_PROJECT, wct.SCALE_DISCUSSION_571)
    )


async def test_the_snapshot_is_flushed_before_the_first_write() -> None:
    box = FakeWallbox()
    _outcome, events = await _run(box)

    assert events[0] == "snapshot touched=[] writes=0"
    assert "touched=[21202] writes=0" in events[1]


async def test_the_cap_is_obeyed() -> None:
    box = FakeWallbox()
    await _run(box, max_amps=8.0)

    words = [w for a, w in box.writes if a == wct.OUTPUT_CURRENT][:-1]
    assert words == [60, 80]


# -- the scale error the test exists to find -------------------------------------


async def test_a_decade_error_is_found_before_a_single_write() -> None:
    """A setting of 1000 is 100 A at 0.1 A per count and 10 A at 0.01."""
    box = FakeWallbox(scale=0.01, setting=1000)
    outcome, _ = await _run(box)

    assert outcome.code == 4
    assert box.writes == []
    assert "0.01" in outcome.conditions["scale_before_writing"]


async def test_a_car_that_stops_when_offered_6_a_is_a_decade_error_too() -> None:
    """The step-level evidence: charging before, stopped by the first write."""
    box = FakeWallbox(scale=0.01, setting=160, until_first_write_reads_as=0.1)
    outcome, _ = await _run(box)

    assert outcome.code == 4
    assert outcome.steps[0].verdict == wct.DECADE
    # It stopped at the first step: no point offering more.
    assert len(outcome.steps) == 1
    # The last write is the restore; the steps never went past 100.
    assert max(w for _a, w in box.writes[:-1]) <= 100
    assert box.holding == box.original


async def test_a_car_that_stops_after_following_is_not_a_decade_error() -> None:
    """6 A followed already proves 0.1 A per count; a stop at 8 A is the car's."""
    box = FakeWallbox(car_stops_at_a=8.0, car_stop_status=6)
    outcome, _ = await _run(box)

    assert [s.verdict for s in outcome.steps] == [wct.CONFIRMED, wct.INCONCLUSIVE]
    assert outcome.steps[1].detail == "the car stopped at 8.0 A (status completed)"
    assert outcome.code == 3
    assert box.holding == box.original


async def test_a_car_that_suspends_itself_at_the_first_step_is_not_a_decade() -> None:
    """Status 5 is the vehicle's own pause, not the pilot it was offered."""
    box = FakeWallbox(
        scale=0.01, setting=160, until_first_write_reads_as=0.1, stop_status=5
    )
    outcome, _ = await _run(box)

    assert [s.verdict for s in outcome.steps] == [wct.INCONCLUSIVE]
    assert outcome.steps[0].detail == (
        "the car stopped at 6.0 A (status suspended by the vehicle)"
    )
    assert outcome.code == 3


async def test_a_first_stop_into_standby_is_still_a_decade_error() -> None:
    box = FakeWallbox(
        scale=0.01, setting=160, until_first_write_reads_as=0.1, stop_status=2
    )
    outcome, _ = await _run(box)

    assert [s.verdict for s in outcome.steps] == [wct.DECADE]
    assert outcome.code == 4


# -- what it declines to do -------------------------------------------------------


async def test_no_leave_is_a_dry_run_that_writes_nothing() -> None:
    box = FakeWallbox()
    outcome, _ = await _run(box, leave=False)

    assert box.writes == []
    assert outcome.code == 0
    assert outcome.conditions["dry_run"] == wct.DRY_RUN_MEANS
    assert outcome.steps == ()


async def test_no_snapshot_means_no_writes() -> None:
    box = FakeWallbox()
    outcome, _ = await _run(box, snapshot=False)

    assert box.writes == []
    assert outcome.code == 2
    assert "snapshot" in outcome.conditions["guard"]


async def test_a_device_that_is_not_a_wallbox_is_left_alone() -> None:
    box = FakeWallbox(name="SH10RT")
    outcome, _ = await _run(box)

    assert box.writes == []
    assert outcome.code == 2


async def test_a_setting_above_the_rating_is_not_understood_and_not_touched() -> None:
    box = FakeWallbox(setting=5000, rated=320)
    outcome, _ = await _run(box)

    assert box.writes == []
    assert outcome.code == 2


async def test_without_a_car_only_the_plumbing_is_checked() -> None:
    box = FakeWallbox(charging=False)
    outcome, _ = await _run(box)

    assert outcome.code == 3
    assert [s.verdict for s in outcome.steps] == [wct.MATCHED] * 3
    assert any("no car" in sentence for sentence in outcome.unestablished)
    assert box.holding == box.original


# -- readback ------------------------------------------------------------------------


async def test_the_stale_same_session_read_does_not_fool_the_raw_leg() -> None:
    """The same session answered 4242; the fresh one told the truth."""
    box = FakeWallbox(stale=True)
    outcome, _ = await _run(box)

    assert outcome.code == 0


async def test_a_port_without_a_fresh_session_cannot_call_the_raw_leg_independent() -> (
    None
):
    box = FakeWallbox(fresh=False, stale=False)
    outcome, _ = await _run(box)

    assert outcome.code == 3
    assert any("not independent" in s for s in outcome.unestablished)


async def test_a_word_that_does_not_stay_is_a_mismatch_and_ends_the_steps() -> None:
    box = FakeWallbox()
    original_write = box.write

    async def lossy(address: int, word: int) -> None:
        # The register keeps a different word than was sent.
        await original_write(address, word)
        if word != box.original[address]:
            box.holding[address] = word + 1

    box.write = lossy  # type: ignore[method-assign]
    outcome, _ = await _run(box)

    assert outcome.steps[0].verdict == wct.MISMATCH
    assert len(outcome.steps) == 1
    assert outcome.code == 3
    assert box.holding == box.original


# -- refusal, loss and the restore -------------------------------------------------


async def test_a_refused_write_is_recorded_with_its_exception_and_nothing_is_left() -> (
    None
):
    box = FakeWallbox(refuse={wct.OUTPUT_CURRENT})
    outcome, _ = await _run(box)

    assert outcome.steps[0].verdict == wct.REFUSED
    assert "IllegalDataValueError" in outcome.conditions["refusals"][wct.OUTPUT_CURRENT]
    assert outcome.code == 3
    assert box.holding == box.original


async def test_a_busy_answer_is_dropped_not_refused() -> None:
    """0x06 is an exception response that says nothing about the register."""

    class Busy(FakeWallbox):
        async def write(self, address: int, word: int) -> None:
            if address == wct.OUTPUT_CURRENT and word != self.original[address]:
                raise ServerDeviceBusyError(message="busy")
            await super().write(address, word)

    box = Busy()
    outcome, _ = await _run(box)

    assert outcome.steps[0].verdict == wct.DROPPED
    assert box.holding == box.original


@pytest.mark.parametrize(
    ("refusals", "reads_fail", "verdict"),
    [(1, False, wct.CONFIRMED), (99, False, wct.REFUSED), (99, True, wct.DROPPED)],
)
async def test_0x04_is_asked_again_before_it_is_a_refusal(
    refusals: int, reads_fail: bool, verdict: str
) -> None:
    """A busy WiNet-S answers 0x04 too, and a refusal is kept for good."""

    class Failing(FakeWallbox):
        left = refusals
        failed = False

        async def write(self, address: int, word: int) -> None:
            if word != self.original[address] and self.left:
                self.left -= 1
                self.failed = reads_fail
                raise ServerDeviceFailureError(message="server device failure")
            await super().write(address, word)

        async def read(self, space: str, address: int, count: int) -> list[int]:
            if self.failed:
                self.failed = False
                raise ServerDeviceFailureError(message="server device failure")
            return await super().read(space, address, count)

    box = Failing()
    outcome, _ = await _run(box)

    assert outcome.steps[0].verdict == verdict
    assert box.holding == box.original


async def test_a_write_that_times_out_is_dropped_not_refused() -> None:
    """`ModbusTimeoutError` is a `ModbusError`, and still no answer.

    A refusal is established for good in the ledger; a timeout is tried again.
    """

    class TimesOut(FakeWallbox):
        async def write(self, address: int, word: int) -> None:
            if address == wct.OUTPUT_CURRENT and word != self.original[address]:
                raise ModbusTimeoutError("no answer")
            await super().write(address, word)

    box = TimesOut()
    outcome, _ = await _run(box)

    assert outcome.steps[0].verdict == wct.DROPPED
    assert "ModbusTimeoutError" in outcome.conditions["refusals"][wct.OUTPUT_CURRENT]
    assert box.holding == box.original


async def test_a_link_lost_for_good_is_a_house_left_changed() -> None:
    """No write lands any more, the restore's included, so it is exit 5."""
    box = FakeWallbox(drop_writes_after=1)
    outcome, _ = await _run(box)

    assert outcome.steps[-1].verdict == wct.DROPPED
    assert box.holding != box.original
    assert outcome.code == 5


async def test_a_restore_that_cannot_land_is_code_5_and_is_tried_again() -> None:
    box = FakeWallbox(restore_fails=True)
    outcome, _ = await _run(box)

    assert outcome.code == 5
    assert outcome.not_restored
    assert outcome.not_restored[0].attempts == wct.RESTORE_ATTEMPTS


async def test_a_cancelled_run_still_finishes_its_restore() -> None:
    box = FakeWallbox()
    run = wct.WallboxCapabilityTest(
        box, wct.Options(leave=True), clock=FakeClock(), on_snapshot=_noop_snapshot
    )
    task = asyncio.ensure_future(run.async_run())
    # Let it get into the steps, then cancel.
    for _ in range(40):
        await asyncio.sleep(0)
    task.cancel()
    with contextlib.suppress(asyncio.CancelledError):
        await task
    assert box.holding == box.original


async def _noop_snapshot(_data: dict[str, Any]) -> None:
    return None


# -- start and stop --------------------------------------------------------------


async def test_start_stop_runs_only_when_asked_and_resumes_the_charge() -> None:
    box = FakeWallbox()
    outcome, _ = await _run(box, start_stop=True)

    names = [s.name for s in outcome.steps]
    assert "start/stop" in names
    assert outcome.steps[-1].verdict == wct.CONFIRMED
    assert box.holding == box.original


async def test_start_stop_is_not_run_by_default() -> None:
    box = FakeWallbox()
    await _run(box)

    assert box.writes
    assert all(a != wct.START_STOP for a, _w in box.writes)


def _self_started(**changes: Any) -> tuple[FakeWallbox, FakeClock]:
    """Return a wallbox whose car charges with 21212 at stop, as at gerd's."""
    clock = FakeClock()
    return FakeWallbox(started_by_itself=True, clock=clock, **changes), clock


async def test_a_car_that_started_by_itself_is_stopped_and_started() -> None:
    """21212 reads 1 while it charges (gerd, 2026-11-29): a command, not a state.

    Afterwards the car charges, so the register keeps the start: the 1 it read
    is a stop.
    """
    box, clock = _self_started()
    outcome = await _stop_and_start(box, clock)

    (step,) = outcome.steps
    assert step.verdict == wct.CONFIRMED
    assert "by itself" in step.detail
    (row,) = outcome.restores
    assert row.restored
    assert row.detail == wct.LEFT_STARTED
    assert box.writes[-1] == (wct.START_STOP, wct.START_WORD)
    assert box._live()[0] == wct.CHARGING
    assert outcome.code == 0


async def test_a_stop_that_needs_a_change_is_written_after_a_start() -> None:
    box, clock = _self_started(stop_needs_a_change=True)
    outcome = await _stop_and_start(box, clock)

    assert outcome.steps[0].verdict == wct.CONFIRMED
    assert outcome.conditions["stop_needed_a_start_first"] is True
    words = [w for a, w in box.writes if a == wct.START_STOP]
    assert words[:4] == [1, 0, 1, 0]
    assert box._live()[0] == wct.CHARGING


async def test_a_start_that_clears_the_current_is_followed_by_an_offer() -> None:
    """KevinD987's report: without one the car stays suspended."""
    box, clock = _self_started(start_zeroes_current=True, setting=320)
    outcome = await _stop_and_start(box, clock)

    assert outcome.steps[0].verdict == wct.CONFIRMED
    assert outcome.conditions["start_left_current_word"] == 0
    # The run offers no more than the cap; the restore puts the house's back.
    offered = [w for a, w in box.writes if a == wct.OUTPUT_CURRENT]
    assert offered[0] == 100
    assert box.holding[wct.OUTPUT_CURRENT] == 320
    assert box._live()[0] == wct.CHARGING
    assert not outcome.not_restored


async def test_the_current_is_offered_only_after_the_start() -> None:
    """Evcc's order; a car that started by itself followed no offer."""
    box, _clock = _self_started()
    outcome, _ = await _run(box, start_stop=True)

    addresses = [a for a, _w in box.writes]
    assert addresses.index(wct.START_STOP) < addresses.index(wct.OUTPUT_CURRENT)
    assert [s.name for s in outcome.steps].count("start/stop") == 1
    assert not outcome.not_restored


async def test_a_self_started_car_that_stays_away_is_offered_nothing() -> None:
    """No current step against a stopped car: it would read as a decade."""
    clock = FakeClock()
    box = FakeWallbox(started_by_itself=True, clock=clock, resumes_after_starts=99)

    async def keep(_data: dict[str, Any]) -> None:
        return None

    outcome = await wct.WallboxCapabilityTest(
        box,
        wct.Options(leave=True, standalone=True, start_stop=True),
        clock=clock,
        on_snapshot=keep,
    ).async_run()

    assert all(a != wct.OUTPUT_CURRENT for a, _w in box.writes)
    assert outcome.code == 5
    (row,) = outcome.not_restored
    assert row.address == wct.START_STOP
    assert row.detail == wct.ON_SITE


async def test_a_self_started_car_unplugged_meanwhile_gets_its_stop_back() -> None:
    """With no car the 1 stops nothing, so the register goes back as found."""
    box, clock = _self_started(unplugs_on_stop=True)
    outcome = await _stop_and_start(box, clock)

    assert box.holding == box.original
    assert not outcome.not_restored
    assert outcome.conditions["charge_after"] == wct.UNPLUGGED


async def test_a_refused_stop_leaves_a_self_started_car_as_found() -> None:
    """Nothing landed: the register still reads 1, the car charges, no alarm."""
    box, clock = _self_started(refuse={wct.START_STOP})
    outcome = await _stop_and_start(box, clock)

    assert outcome.steps[0].verdict == wct.REFUSED
    assert box.holding == box.original
    assert not outcome.not_restored
    assert outcome.code == 3


async def test_a_self_started_car_that_ignores_the_stop_is_inconclusive() -> None:
    box, clock = _self_started(ignores_start_stop=True)
    outcome = await _stop_and_start(box, clock)

    assert outcome.steps[0].verdict == wct.INCONCLUSIVE
    assert outcome.code == 3
    assert box._live()[0] == wct.CHARGING


async def test_the_phase_is_switched_on_a_self_started_car() -> None:
    box, _clock = _self_started()
    outcome, _ = await _run(box, current=False, phase_charging=True)

    assert outcome.steps[-1].verdict == wct.CONFIRMED
    assert box.holding[wct.PHASE_SETPOINT] == box.original[wct.PHASE_SETPOINT]
    assert box._live()[0] == wct.CHARGING


async def test_a_dead_run_that_stopped_a_self_started_car_starts_it_again() -> None:
    """From the saved snapshot: never the 1 that would keep the car stopped."""
    box, clock = _self_started()
    await box.write(wct.START_STOP, wct.STOP_WORD)
    box.writes.clear()
    run = wct.WallboxCapabilityTest(box, wct.Options(leave=True), clock=clock)
    run.snapshot = {
        "raw": dict(box.original),
        "touched": [wct.START_STOP],
        "charging_at_start": True,
    }
    await run.async_restore()

    assert box.writes == [(wct.START_STOP, wct.START_WORD)]
    assert box._live()[0] == wct.CHARGING
    assert all(row.restored for row in run.restores)


def test_the_candidate_scales_are_typed_here_and_not_read_from_the_library() -> None:
    from sungrow_modbus.wallbox.registers import WallboxSettings

    field = WallboxSettings.declared_fields["output_current_setting"]
    # They meet: the library's scale is one of the two hypotheses, and the
    # hypotheses are not derived from it.
    assert field.scale in (wct.SCALE_THIS_PROJECT, wct.SCALE_DISCUSSION_571)
    assert math.isclose(wct.SCALE_THIS_PROJECT, 0.1)
    assert math.isclose(wct.SCALE_DISCUSSION_571, 0.01)


# -- enable and phase -------------------------------------------------------------


async def test_enable_is_not_run_by_default() -> None:
    box = FakeWallbox()
    await _run(box)

    assert box.writes
    assert all(a not in (wct.ENABLED, wct.PHASE_SETPOINT) for a, _w in box.writes)


@pytest.mark.parametrize("charging", [True, False])
async def test_the_charge_point_is_never_disabled(charging: bool) -> None:
    """At gerd's a disable ended a charge the enable written back did not resume."""
    box = FakeWallbox(charging=charging)
    outcome, _ = await _run(box, enable=True)

    step = next(s for s in outcome.steps if s.name == "enable")
    assert step.verdict == wct.SKIPPED
    assert step.detail == wct.ENABLE_NEVER
    assert all(a != wct.ENABLED for a, _w in box.writes)
    assert box.holding == box.original


async def test_enable_is_skipped_when_the_register_already_reads_disabled() -> None:
    box = FakeWallbox(enabled=0)
    outcome, _ = await _run(box, enable=True)

    assert all(a != wct.ENABLED for a, _w in box.writes)
    assert any(s.name == "enable" and s.verdict == wct.SKIPPED for s in outcome.steps)


async def test_the_phase_is_never_switched_with_a_car_charging() -> None:
    box = FakeWallbox(charging=True)
    outcome, _ = await _run(box, phase=True)

    assert all(a != wct.PHASE_SETPOINT for a, _w in box.writes)
    step = next(s for s in outcome.steps if s.name == "phase")
    assert step.verdict == wct.SKIPPED
    assert outcome.code == 3


async def test_the_phase_follows_when_nothing_is_flowing_and_is_put_back() -> None:
    box = FakeWallbox(charging=False, phase=0)
    outcome, _ = await _run(box, phase=True)

    step = next(s for s in outcome.steps if s.name == "phase")
    assert step.verdict == wct.CONFIRMED
    written = [w for a, w in box.writes if a == wct.PHASE_SETPOINT]
    assert written[0] == 1  # the other of the two words, and only those two
    assert set(written) <= {0, 1}
    assert box.holding == box.original


async def test_a_phase_that_does_not_follow_is_inconclusive_and_still_restored() -> (
    None
):
    """A single-phase unit takes the write and stays single phase."""
    box = FakeWallbox(charging=False, phase=1, phase_follows=False)
    outcome, _ = await _run(box, phase=True)

    step = next(s for s in outcome.steps if s.name == "phase")
    assert step.verdict == wct.INCONCLUSIVE
    assert outcome.code == 3
    assert box.holding == box.original


async def test_a_setting_that_cannot_be_read_is_not_written() -> None:
    """A lost read is not a refusal, and nothing is written that cannot be put back."""
    box = FakeWallbox(charging=False)
    real = box.read

    async def read(space: str, address: int, count: int) -> list[int]:
        if space == "holding" and address == wct.PHASE_SETPOINT:
            raise ModbusTimeoutError("no answer")
        return await real(space, address, count)

    box.read = read  # type: ignore[method-assign]
    outcome, _ = await _run(box, phase=True)

    assert all(a != wct.PHASE_SETPOINT for a, _w in box.writes)
    assert "phase" in outcome.conditions["unreadable"]
    assert any(s.name == "phase" and s.verdict == wct.SKIPPED for s in outcome.steps)


async def test_a_setting_of_0_is_not_written_over() -> None:
    """Idle at gerd's the setting read 0; its meaning is not established."""
    box = FakeWallbox(charging=False, setting=0)
    outcome, _ = await _run(box)

    assert box.writes == []
    assert outcome.code == 2
    assert "reads 0" in outcome.conditions["guard"]


async def test_a_setting_of_0_still_allows_a_dry_run() -> None:
    box = FakeWallbox(charging=False, setting=0)
    outcome, _ = await _run(box, leave=False)

    assert box.writes == []
    assert outcome.code == 0


# -- the paths that decide whether a charger is left changed -----------------------


def _refuse_the_nth_write_to(box: FakeWallbox, address: int, n: int) -> None:
    """Refuse the n-th write to one address (1-based), as the device would."""
    real = box.write
    seen = {"count": 0}

    async def write(at: int, word: int) -> None:
        if at == address:
            seen["count"] += 1
            if seen["count"] == n:
                raise IllegalDataValueError
        await real(at, word)

    box.write = write  # type: ignore[method-assign]


async def test_a_model_name_that_cannot_be_read_is_code_1_and_nothing_is_written() -> (
    None
):
    box = FakeWallbox()
    real = box.read

    async def read(space: str, address: int, count: int) -> list[int]:
        if address == MODEL_NAME.address:
            raise ModbusTimeoutError("no answer")
        return await real(space, address, count)

    box.read = read  # type: ignore[method-assign]
    outcome, _ = await _run(box)

    assert outcome.code == 1
    assert box.writes == []


async def test_a_wallbox_reporting_a_fault_is_left_alone() -> None:
    box = FakeWallbox()
    real = box._words

    def words(space: str, address: int, count: int) -> list[int]:
        if space == "input" and address == wct.CHARGING_STATUS_ADDRESS:
            return [9]
        return real(space, address, count)

    box._words = words  # type: ignore[method-assign]
    outcome, _ = await _run(box)

    assert outcome.code == 2
    assert box.writes == []


@pytest.mark.parametrize("max_amps", [0.0, -1.0])
async def test_a_cap_that_is_not_positive_is_refused(max_amps: float) -> None:
    box = FakeWallbox()
    outcome, _ = await _run(box, max_amps=max_amps)

    assert outcome.code == 2
    assert box.writes == []


async def test_a_cap_below_the_lowest_step_writes_nothing() -> None:
    box = FakeWallbox()
    outcome, _ = await _run(box, max_amps=5.0)

    assert outcome.code == 3
    assert box.writes == []
    assert any("below the lowest step" in s for s in outcome.unestablished)


async def test_a_link_lost_mid_run_is_reported_and_the_restore_still_runs() -> None:
    box = FakeWallbox()
    real = box.read
    reads = {"n": 0}

    async def read(space: str, address: int, count: int) -> list[int]:
        reads["n"] += 1
        if reads["n"] == 12:  # after the first write
            raise ModbusTimeoutError("the link dropped")
        return await real(space, address, count)

    box.read = read  # type: ignore[method-assign]
    outcome, _ = await _run(box)

    assert outcome.conditions["guard"] == "the wallbox stopped answering"
    assert outcome.code in (3, 5)
    assert box.holding == box.original


async def test_a_car_that_limits_itself_leaves_the_scale_unsettled() -> None:
    """Offered 6 A and up, a car that takes 3 A says nothing about the scale."""
    box = FakeWallbox(car_max_a=3.0)
    outcome, _ = await _run(box)

    assert [s.verdict for s in outcome.steps] == [wct.INCONCLUSIVE] * 3
    assert outcome.code == 3
    assert any("did not settle the scale" in s for s in outcome.unestablished)
    assert box.holding == box.original


async def test_a_draw_that_cannot_separate_the_readings_is_said_so() -> None:
    """A car drawing 1 A against a setting of 160 fits 16 A and 1.6 A alike."""
    box = FakeWallbox(car_max_a=1.0)
    outcome, _ = await _run(box, leave=False)

    assert any("does not separate" in s for s in outcome.unestablished)
    assert box.writes == []


async def test_a_refused_stop_ends_the_step_and_nothing_is_left() -> None:
    box = FakeWallbox()
    _refuse_the_nth_write_to(box, wct.START_STOP, 1)
    outcome, _ = await _run(box, start_stop=True)

    step = next(s for s in outcome.steps if s.name == "stop")
    assert step.verdict == wct.REFUSED
    assert outcome.code == 3
    assert box.holding == box.original


async def test_a_refused_start_is_still_put_back_by_the_restore() -> None:
    """Stopped, and the start refused: the restore writes the original 0 again."""
    box = FakeWallbox()
    _refuse_the_nth_write_to(box, wct.START_STOP, 2)
    outcome, _ = await _run(box, start_stop=True)

    step = next(s for s in outcome.steps if s.name == "start")
    assert step.verdict == wct.REFUSED
    assert box.holding[wct.START_STOP] == wct.START_WORD
    assert all(row.restored for row in outcome.restores)


async def test_a_wallbox_that_ignores_stop_is_inconclusive() -> None:
    box = FakeWallbox(ignores_start_stop=True)
    outcome, _ = await _run(box, start_stop=True)

    step = next(s for s in outcome.steps if s.name == "start/stop")
    assert step.verdict == wct.INCONCLUSIVE
    assert outcome.code == 3


async def test_start_stop_without_a_car_is_skipped() -> None:
    box = FakeWallbox(charging=False)
    outcome, _ = await _run(box, start_stop=True)

    assert all(a != wct.START_STOP for a, _w in box.writes)
    assert any(
        s.name == "start/stop" and s.verdict == wct.SKIPPED for s in outcome.steps
    )


async def test_an_enable_register_that_cannot_be_read_is_not_written() -> None:
    box = FakeWallbox(charging=False)
    real = box.read

    async def read(space: str, address: int, count: int) -> list[int]:
        if space == "holding" and address == wct.ENABLED:
            raise ModbusTimeoutError("no answer")
        return await real(space, address, count)

    box.read = read  # type: ignore[method-assign]
    outcome, _ = await _run(box, enable=True)

    assert all(a != wct.ENABLED for a, _w in box.writes)
    assert any(s.name == "enable" and s.verdict == wct.SKIPPED for s in outcome.steps)


async def test_a_refused_phase_write_ends_the_step() -> None:
    box = FakeWallbox(charging=False)
    _refuse_the_nth_write_to(box, wct.PHASE_SETPOINT, 1)
    outcome, _ = await _run(box, phase=True)

    step = next(s for s in outcome.steps if s.name == "phase")
    assert step.verdict == wct.REFUSED
    assert box.holding == box.original


async def test_a_restore_whose_check_read_fails_is_tried_again_and_reported() -> None:
    """A restore is a statement about where the register is: no read, no claim."""
    box = FakeWallbox()
    real = box.read_fresh
    state = {"restoring": False}
    real_write = box.write

    async def write(address: int, word: int) -> None:
        if word == box.original.get(address) and box.writes:
            state["restoring"] = True
        await real_write(address, word)

    async def read_fresh(space: str, address: int, count: int) -> list[int]:
        if state["restoring"]:
            raise ModbusTimeoutError("no answer")
        return await real(space, address, count)

    box.write = write  # type: ignore[method-assign]
    box.read_fresh = read_fresh  # type: ignore[method-assign]
    outcome, _ = await _run(box)

    assert outcome.code == 5
    assert outcome.not_restored
    assert outcome.not_restored[0].attempts == wct.RESTORE_ATTEMPTS


# -- a current that goes back late ------------------------------------------------


async def _currents(box: FakeWallbox, clock: FakeClock) -> wct.Outcome:
    """Run the current steps alone, on the clock the wallbox is late by."""
    return await wct.WallboxCapabilityTest(
        box,
        wct.Options(leave=True, standalone=True),
        clock=clock,
        on_snapshot=_noop_snapshot,
    ).async_run()


@pytest.mark.parametrize("fresh", [True, False])
async def test_a_current_that_goes_back_late_is_no_alarm(fresh: bool) -> None:
    """Up to a few minutes at gerd's, 2026-11-29: four false exit 5."""
    clock = FakeClock()
    box = FakeWallbox(clock=clock, setting=320, restore_lands_after_s=150, fresh=fresh)
    outcome = await _currents(box, clock)

    assert not outcome.not_restored
    assert outcome.code != 5
    assert 120 <= outcome.conditions["current_back_after_s"] <= 210
    assert box.holding == box.original


async def test_a_current_that_never_goes_back_is_still_exit_5() -> None:
    clock = FakeClock()
    box = FakeWallbox(clock=clock, setting=320, restore_lands_after_s=1e9)
    outcome = await _currents(box, clock)

    assert outcome.code == 5
    (row,) = outcome.not_restored
    assert row.address == wct.OUTPUT_CURRENT
    assert row.detail == "read 100, wanted 320"
    # The attempts, and once more halfway through the wait.
    restores = [w for w in box.writes if w == (wct.OUTPUT_CURRENT, 320)]
    assert len(restores) == wct.RESTORE_ATTEMPTS + 1


async def test_one_look_at_the_house_word_is_not_back() -> None:
    """An offer that lands late, after the restore's write, moves it again."""
    clock = FakeClock()
    box = FakeWallbox(clock=clock, setting=320, restore_lands_after_s=1e9)
    looks: list[int] = []
    real = box.read_fresh

    async def read_fresh(space: str, address: int, count: int) -> list[int]:
        if box.writes and box.writes[-1] == (wct.OUTPUT_CURRENT, 320):
            looks.append(1)
            if len(looks) == wct.RESTORE_ATTEMPTS + 1:
                return [320]
        return await real(space, address, count)

    box.read_fresh = read_fresh  # type: ignore[method-assign]
    outcome = await _currents(box, clock)

    assert len(looks) > wct.RESTORE_ATTEMPTS + 1
    assert outcome.code == 5


@pytest.mark.parametrize("plugged", [False, True])
async def test_a_current_held_at_0_is_back_only_once_the_car_is_gone(
    plugged: bool,
) -> None:
    """With no car the wallbox holds 0, whatever is written (gerd, 2026-11-29)."""
    clock = FakeClock()
    box = FakeWallbox(clock=clock, setting=320, restore_lands_after_s=1e9)
    real = box.write

    async def write(address: int, word: int) -> None:
        await real(address, word)
        if (address, word) == (wct.OUTPUT_CURRENT, 320):
            box.holding[wct.OUTPUT_CURRENT] = 0
            box.plugged = box.charging = plugged

    box.write = write  # type: ignore[method-assign]
    run = wct.WallboxCapabilityTest(box, wct.Options(), clock=clock)
    run.snapshot = {"raw": dict(box.original), "touched": [wct.OUTPUT_CURRENT]}
    await run.async_restore()

    (row,) = run.restores
    assert row.restored is not plugged
    assert (row.detail == wct.ZERO_UNPLUGGED) is not plugged
    assert (run.code == 5) is plugged


async def test_a_refused_restore_is_not_waited_for() -> None:
    clock = FakeClock()
    box = FakeWallbox(clock=clock, restore_fails=True)
    outcome = await _currents(box, clock)

    assert outcome.code == 5
    assert clock.now < wct.LATE_SECONDS / 2


# -- the checks a charging session can answer -----------------------------------


def _verdicts(outcome: wct.Outcome) -> dict[str, str]:
    return {step.name: step.verdict for step in outcome.steps}


async def test_the_offer_is_followed_across_the_range_and_back() -> None:
    box = FakeWallbox(setting=160)
    outcome, _ = await _run(box, follow=True, max_amps=12.0, cap_explicit=True)

    assert _verdicts(outcome)["current follow"] == wct.CONFIRMED
    rows = outcome.conditions["follow"]
    assert [r["offered_a"] for r in rows] == [6.0, 8.0, 10.0, 12.0, 10.0, 8.0, 6.0]
    assert [r["direction"] for r in rows] == ["up"] * 4 + ["down"] * 3
    assert all(r["seconds"] is not None for r in rows)
    assert box.holding == box.original
    assert outcome.code == 0


async def test_a_car_that_stops_following_is_the_cars_limit_not_a_failure() -> None:
    box = FakeWallbox(setting=160, car_max_a=9.0)
    outcome, _ = await _run(box, follow=True, max_amps=14.0, cap_explicit=True)

    assert _verdicts(outcome)["current follow"] == wct.CONFIRMED
    assert any(r["limited"] for r in outcome.conditions["follow"])
    assert "stopped following" in next(
        s.detail for s in outcome.steps if s.name == "current follow"
    )


async def test_a_stop_in_the_follow_after_a_followed_step_is_inconclusive() -> None:
    box = FakeWallbox(setting=160, car_stops_at_a=8.0, car_stop_status=6)
    outcome, _ = await _run(
        box, current=False, follow=True, max_amps=12.0, cap_explicit=True
    )

    step = next(s for s in outcome.steps if s.name == "current follow")
    assert (step.verdict, step.detail) == (
        wct.INCONCLUSIVE,
        "the car stopped at 8.0 A (status completed)",
    )
    assert [r["offered_a"] for r in outcome.conditions["follow"]] == [6.0, 8.0]
    assert outcome.code == 3
    assert box.holding == box.original


@pytest.mark.parametrize(
    ("status", "verdict", "code"),
    [
        (2, wct.DECADE, 4),
        (4, wct.DECADE, 4),
        (5, wct.INCONCLUSIVE, 3),
        (1, wct.INCONCLUSIVE, 3),
    ],
)
async def test_a_first_stop_in_the_follow_is_a_decade_only_into_standby_or_suspended(
    status: int, verdict: str, code: int
) -> None:
    box = FakeWallbox(
        scale=0.01, setting=160, until_first_write_reads_as=0.1, stop_status=status
    )
    outcome, _ = await _run(
        box, current=False, follow=True, max_amps=12.0, cap_explicit=True
    )

    assert _verdicts(outcome)["current follow"] == verdict
    assert outcome.code == code


async def test_follow_needs_a_car() -> None:
    box = FakeWallbox(charging=False)
    outcome, _ = await _run(box, follow=True)

    assert _verdicts(outcome)["current follow"] == wct.SKIPPED
    assert outcome.code == 3


async def test_available_current_is_compared_with_the_setting() -> None:
    box = FakeWallbox(setting=160, available_offset_a=1.0)
    outcome, _ = await _run(box, follow=True, max_amps=10.0, cap_explicit=True)

    step = next(s for s in outcome.steps if s.name == "available current")
    assert step.verdict == wct.CONFIRMED
    assert "plus 1 A" in step.detail


async def test_an_available_current_that_is_nothing_known_is_inconclusive() -> None:
    box = FakeWallbox(setting=160, available_offset_a=3.5)
    outcome, _ = await _run(box, follow=True, max_amps=10.0, cap_explicit=True)

    step = next(s for s in outcome.steps if s.name == "available current")
    assert step.verdict == wct.INCONCLUSIVE


async def test_nothing_under_the_minimum_is_ever_offered() -> None:
    """5 A and 0 left gerd's wallbox suspended until a current was written."""
    box = FakeWallbox(setting=160)
    outcome, _ = await _run(box, below_minimum=True, max_amps=10.0, cap_explicit=True)

    assert _verdicts(outcome)["below minimum"] == wct.SKIPPED
    assert not any(w < 60 for a, w in box.writes if a == wct.OUTPUT_CURRENT)
    assert box.holding == box.original


async def test_below_minimum_is_not_run_on_a_default_cap() -> None:
    box = FakeWallbox(setting=160)
    outcome, _ = await _run(box, below_minimum=True)

    assert _verdicts(outcome)["below minimum"] == wct.SKIPPED
    assert not any(w < 60 for a, w in box.writes if a == wct.OUTPUT_CURRENT)


async def test_above_the_rating_is_clamped_or_not_and_the_setting_goes_back() -> None:
    clamped, _ = await _run(
        FakeWallbox(setting=160, clamp_to_rating=True),
        above_rating=True,
        max_amps=32.0,
        cap_explicit=True,
    )
    free_box = FakeWallbox(setting=160, clamp_to_rating=False)
    free, _ = await _run(free_box, above_rating=True, max_amps=32.0, cap_explicit=True)

    assert _verdicts(clamped)["above rating"] == wct.CLAMPED
    assert _verdicts(free)["above rating"] == wct.NOT_CLAMPED
    offered = [w for a, w in free_box.writes if a == wct.OUTPUT_CURRENT]
    assert 330 in offered
    # The house's own word is written straight after, before the final restore.
    assert offered[offered.index(330) + 1] == 160


async def test_above_the_rating_never_exceeds_the_owners_cap() -> None:
    box = FakeWallbox(setting=160)
    outcome, _ = await _run(box, above_rating=True, max_amps=10.0, cap_explicit=True)

    assert _verdicts(outcome)["above rating"] == wct.SKIPPED
    stepped = [w for a, w in box.writes if a == wct.OUTPUT_CURRENT][:-1]
    assert max(stepped, default=0) <= 100


async def test_above_the_rating_refused() -> None:
    box = FakeWallbox(setting=160)

    class Refusing(FakeWallbox):
        async def write(self, address: int, word: int) -> None:
            if address == wct.OUTPUT_CURRENT and word > self.rated:
                raise IllegalDataValueError(message="illegal data value")
            await super().write(address, word)

    refusing = Refusing(setting=160)
    outcome, _ = await _run(
        refusing, above_rating=True, max_amps=32.0, cap_explicit=True
    )

    assert _verdicts(outcome)["above rating"] == wct.REFUSED
    assert box.writes == []
    assert refusing.holding == refusing.original


async def test_start_stop_is_timed_and_enable_never_written() -> None:
    box = FakeWallbox()
    outcome, _ = await _run(box, start_stop=True, enable=True)

    assert set(outcome.conditions["start_stop_seconds"]) == {"stop", "resume"}
    assert outcome.conditions["start_stop_seconds"]["stop"] is not None
    assert "enable_seconds" not in outcome.conditions


async def test_the_phase_is_switched_with_a_car_charging_in_evcc_order() -> None:
    box = FakeWallbox(setting=160)
    outcome, _ = await _run(box, phase_charging=True)

    assert _verdicts(outcome)["phase while charging"] == wct.CONFIRMED
    writes = [
        (a, w) for a, w in box.writes if a in (wct.START_STOP, wct.PHASE_SETPOINT)
    ]
    # stop, switch to single, start, stop, switch back, start, then the restore.
    assert writes[:6] == [
        (wct.START_STOP, wct.STOP_WORD),
        (wct.PHASE_SETPOINT, 1),
        (wct.START_STOP, wct.START_WORD),
        (wct.START_STOP, wct.STOP_WORD),
        (wct.PHASE_SETPOINT, 0),
        (wct.START_STOP, wct.START_WORD),
    ]
    assert box.holding == box.original


async def test_the_phase_is_never_written_before_the_stop_is_seen() -> None:
    box = FakeWallbox(setting=160, ignores_start_stop=True)
    outcome, _ = await _run(box, phase_charging=True)

    assert _verdicts(outcome)["phase while charging"] == wct.INCONCLUSIVE
    assert not [w for a, w in box.writes if a == wct.PHASE_SETPOINT]
    assert box.holding == box.original
    assert outcome.code == 3


async def test_a_restore_after_a_dead_run_stops_before_it_moves_the_phase() -> None:
    """A run that died mid-switch: the phase goes back only with the charge stopped."""
    box = FakeWallbox(setting=160)
    box.holding[wct.PHASE_SETPOINT] = 1
    box.holding[wct.START_STOP] = wct.START_WORD
    run = wct.WallboxCapabilityTest(box, wct.Options(), clock=FakeClock())
    run.snapshot = {
        "raw": {wct.PHASE_SETPOINT: 0, wct.START_STOP: wct.START_WORD},
        "touched": [wct.START_STOP, wct.PHASE_SETPOINT],
    }
    await run.async_restore()

    order = [(a, w) for a, w in box.writes]
    assert order[0] == (wct.START_STOP, wct.STOP_WORD)
    assert order.index((wct.PHASE_SETPOINT, 0)) > 0
    assert order[-1] == (wct.START_STOP, wct.START_WORD)
    assert all(row.restored for row in run.restores)


async def test_the_fallback_waits_in_silence_and_reports_what_the_car_is_given() -> (
    None
):
    """Nothing reaches the wallbox for `SILENCE_SECONDS`, so its fallback applies."""
    clock = FakeClock()
    traffic: list[float] = []

    class Timed(FakeWallbox):
        async def read(self, space: str, address: int, count: int) -> list[int]:
            traffic.append(clock.now)
            return await super().read(space, address, count)

        async def read_fresh(self, space: str, address: int, count: int) -> list[int]:
            traffic.append(clock.now)
            return await super().read_fresh(space, address, count)

        async def write(self, address: int, word: int) -> None:
            traffic.append(clock.now)
            await super().write(address, word)

    async def kept(_snapshot: dict[str, Any]) -> None:
        return None

    box = Timed(setting=160)
    run = wct.WallboxCapabilityTest(
        box,
        wct.Options(
            leave=True, standalone=True, fallback=True, max_amps=10.0, cap_explicit=True
        ),
        clock=clock,
        on_snapshot=kept,
    )
    outcome = await run.async_run()

    gaps = [later - earlier for earlier, later in itertools.pairwise(traffic)]
    assert max(gaps) >= wct.SILENCE_SECONDS
    step = next(s for s in outcome.steps if s.name == "fallback")
    assert step.verdict == wct.CONFIRMED
    assert outcome.conditions["fallback"]["silence_s"] == wct.SILENCE_SECONDS
    assert outcome.conditions["fallback"]["setting_after_word"] == 160
    assert box.holding == box.original


async def test_a_car_the_silence_stopped_is_not_an_answer_and_is_put_back() -> None:
    """A wallbox that ends the session on fallback: asked again, and restored.

    With the current and follow checks off nothing was written, so nothing
    used to be put back or watched, and the step read as confirmed.
    """
    clock = FakeClock()

    class Drops(FakeWallbox):
        silent_since: float | None = None

        async def read(self, space: str, address: int, count: int) -> list[int]:
            self._traffic()
            return await super().read(space, address, count)

        async def read_fresh(self, space: str, address: int, count: int) -> list[int]:
            self._traffic()
            return await super().read_fresh(space, address, count)

        def _traffic(self) -> None:
            last, self.silent_since = self.silent_since, clock.now
            if last is not None and clock.now - last >= wct.SILENCE_SECONDS:
                # The fallback of this wallbox: stop, and the setting at 6 A.
                self.holding[wct.START_STOP] = wct.STOP_WORD
                self.holding[wct.OUTPUT_CURRENT] = 60

    async def kept(_snapshot: dict[str, Any]) -> None:
        return None

    box = Drops(setting=160)
    run = wct.WallboxCapabilityTest(
        box,
        wct.Options(
            leave=True,
            standalone=True,
            current=False,
            fallback=True,
            max_amps=10.0,
            cap_explicit=True,
        ),
        clock=clock,
        on_snapshot=kept,
    )
    outcome = await run.async_run()

    step = next(s for s in outcome.steps if s.name == "fallback")
    assert step.verdict == wct.INCONCLUSIVE
    assert "the setting word was 160" in step.detail
    assert outcome.code == 3
    assert {wct.OUTPUT_CURRENT, wct.START_STOP} <= {a for a, _ in box.writes}
    assert all(row.restored for row in run.restores)
    assert box.holding == box.original


async def test_the_fallback_runs_only_with_the_setting_already_back() -> None:
    box = FakeWallbox(setting=160, restore_fails=True)
    outcome, _ = await _run(box, fallback=True, max_amps=10.0, cap_explicit=True)

    assert _verdicts(outcome)["fallback"] == wct.SKIPPED
    assert outcome.code in (3, 5)


async def test_the_fallback_is_not_run_with_a_cap_above_the_houses_setting() -> None:
    box = FakeWallbox(setting=80)
    outcome, _ = await _run(box, fallback=True, max_amps=10.0, cap_explicit=True)

    assert _verdicts(outcome)["fallback"] == wct.SKIPPED
    assert "above the setting" in next(
        s.detail for s in outcome.steps if s.name == "fallback"
    )


async def test_a_port_with_no_fresh_session_is_judged_by_the_car_alone() -> None:
    """Through a dongle or a shared session the readback is stale, not a mismatch."""
    box = FakeWallbox(fresh=False, stale=True)
    outcome, _ = await _run(box)

    assert [s.verdict for s in outcome.steps] == [wct.CONFIRMED] * 3
    assert any("not independent" in n for n in outcome.unestablished)
    assert outcome.code == 3
    assert box.holding == box.original
    assert all(row.restored for row in outcome.restores)


# -- the ledger and the plausibility checks --------------------------------------

from datetime import UTC, datetime, timedelta  # noqa: E402

from sungrow_modbus.wallbox import ledger, plausibility  # noqa: E402


async def _block(box: FakeWallbox, **options: Any) -> dict[str, Any]:
    outcome, _ = await _run(box, **options)
    return ledger.block(
        outcome,
        wct.Options(leave=True, **options),
        transport="tls",
        fresh=box.fresh,
    )


#: The wallbox's own registers' checks are asked only of a wallbox declared standalone.
ALONE = {"standalone": True}


async def test_a_run_without_a_car_leaves_the_scale_missing_until_one_charges() -> None:
    idle = await _block(FakeWallbox(charging=False))
    folded = ledger.fold([idle])
    assert not folded["checks"]["output current"]["established"]
    assert folded["checks"]["output current"]["attempts"] == 0
    assert ledger.due(folded, ledger.Live(1, 0.0), ALONE) == []
    assert ledger.due(folded, ledger.Live(3, 9.0), ALONE) == ["output current"]

    charging = await _block(FakeWallbox())
    both = ledger.fold([idle, charging])
    assert both["checks"]["output current"]["established"]
    assert ledger.awaited(both, ALONE) == []


async def test_a_finding_outranks_a_later_pass() -> None:
    found = await _block(
        FakeWallbox(scale=0.01, setting=160, until_first_write_reads_as=0.1)
    )
    passed = await _block(FakeWallbox())
    folded = ledger.fold([found, passed])

    row = folded["checks"]["output current"]
    assert row["verdict"] == wct.DECADE
    assert row["contradicted_by"] == [wct.CONFIRMED]
    assert folded["code"] == 4


async def test_a_check_that_will_not_settle_is_given_up_after_three_tries() -> None:
    runs = [
        await _block(FakeWallbox(car_max_a=3.0, setting=160))
        for _ in range(MAX_ATTEMPTS)
    ]
    folded = ledger.fold(runs)

    assert not folded["checks"]["output current"]["established"]
    assert ledger.awaited(folded, ALONE) == []
    missing = ledger.still_missing(folded, ALONE)
    assert "not settled after 3 tries" in missing[0]["why"]


async def test_the_checks_a_run_never_does_are_never_waited_for() -> None:
    """No run settles enable or below minimum: auto repeat must not wait for them."""
    options = {"standalone": True, "enable": True, "below_minimum": True}
    folded = ledger.fold([await _block(FakeWallbox(), enable=True, below_minimum=True)])

    assert folded["checks"]["enable"]["verdict"] == wct.SKIPPED
    assert ledger.awaited(folded, options) == []
    assert ledger.due(folded, ledger.Live(3, 9.0, 8.0), options) == []
    missing = {
        row["check"]: row["why"] for row in ledger.still_missing(folded, options)
    }
    assert missing == {
        "enable": f"never run: {wct.ENABLE_NEVER}",
        "below minimum": f"never run: {wct.BELOW_MINIMUM_NEVER}",
    }


async def test_the_checks_a_run_never_does_are_shown_and_never_counted() -> None:
    """T-183: the page says why, and a wallbox can still reach its total.

    The two rows keep their reason in the summary, but neither progress,
    the counters nor the status line's waiting list counts them.
    """
    from sungrow_modbus.capability_test import ledger as inverter_ledger

    options = {"standalone": True, "enable": True, "below_minimum": True}
    folded = ledger.fold([await _block(FakeWallbox(), enable=True, below_minimum=True)])
    rows = ledger.summary_rows(folded, options)

    assert rows["wallbox enable"]["kind"] == inverter_ledger.NEVER_RUN
    assert rows["wallbox enable"]["detail"] == wct.ENABLE_NEVER
    shown = inverter_ledger.with_plausibility(None, rows)
    assert shown is not None
    never = {"wallbox enable", "wallbox below minimum"}
    assert never <= rows.keys()
    assert never.isdisjoint(inverter_ledger.counted(shown))
    assert inverter_ledger.progress(shown)[1] == len(rows) - 2
    assert sum(inverter_ledger.counts(shown).values()) == len(rows) - 2
    assert never.isdisjoint(item["name"] for item in shown["still_missing"])
    assert sum(ledger.counts(folded).values()) == len(folded["checks"]) - 2


async def test_a_wallbox_neither_standalone_nor_managed_awaits_nothing() -> None:
    """Home Assistant cannot write it: auto repeat must not wait for it."""
    assert ledger.awaited(None, {}) == []


async def test_a_managed_wallbox_awaits_the_inverters_checks_and_start_stop() -> None:
    names = {
        name
        for name, _need in ledger.awaited(None, {"managed": True, "start_stop": True})
    }
    assert names == {"user current", "floor", "start/stop"}


async def test_options_decide_which_checks_are_awaited() -> None:
    folded = ledger.fold([await _block(FakeWallbox())])

    names = {
        name for name, _need in ledger.awaited(folded, {"follow": True, "phase": True})
    }
    assert names == {"current follow", "available current", "phase"}
    assert ledger.due(folded, ledger.Live(3, 9.0), {"follow": True, "phase": True}) == [
        "available current",
        "current follow",
    ]


def _reading(**changes: float) -> dict[str, float | None]:
    reading: dict[str, float | None] = {
        "phase_a_voltage": 230.0,
        "phase_b_voltage": 230.0,
        "phase_c_voltage": 230.0,
        "phase_a_current": 10.0,
        "phase_b_current": 10.0,
        "phase_c_current": 10.0,
        "charging_power": 6900.0,
        "session_energy": 1000.0,
        "lifetime_energy": 50000.0,
        "control_pilot_voltage": 6.0,
        "charging_status_raw": 3,
        "unnamed_register_21313": 527,
        "output_current_setting": 10.0,
    }
    reading.update(changes)
    return reading


def test_a_power_that_is_voltage_times_current_matches_and_a_decade_off_is_found() -> (
    None
):
    start = datetime(2026, 11, 9, 12, tzinfo=UTC)
    good, bad = plausibility.WallboxPlausibility(), plausibility.WallboxPlausibility()
    for i in range(25):
        at = start + timedelta(seconds=10 * i)
        good.observe(plausibility.values(_reading()), at)
        bad.observe(plausibility.values(_reading(charging_power=690.0 * 10)), at)
        bad.observe(plausibility.values(_reading(charging_power=69000.0)), at)

    name = "wallbox power times voltage and current"
    assert good.summary()[name]["verdict"] == "matched"
    assert bad.summary()[name]["verdict"] != "matched"


def test_a_counter_that_falls_during_a_session_is_reported_and_21313_is_logged() -> (
    None
):
    start = datetime(2026, 11, 9, 12, tzinfo=UTC)
    state = plausibility.WallboxPlausibility()
    state.observe(plausibility.values(_reading(session_energy=2000.0)), start)
    state.observe(
        plausibility.values(_reading(session_energy=1500.0, unnamed_register_21313=0)),
        start + timedelta(seconds=10),
    )

    row = state.summary()["wallbox energy counters never fall"]
    assert "fell from 2000 to 1500" in row["detail"]
    assert [entry["value"] for entry in state.log] == [527, 0]
    assert state.log[1]["status"] == 3


def test_a_session_restarted_by_a_run_is_not_a_counter_that_fell() -> None:
    """T-095: the test's stop and start restarts the session between two polls.

    Polling stops for a run, so without the interrupt the poll after it is
    judged against the one before it, both charging, a minute apart.
    """
    start = datetime(2026, 11, 9, 12, tzinfo=UTC)
    state = plausibility.WallboxPlausibility()
    state.observe(plausibility.values(_reading(session_energy=1600.0)), start)
    state.interrupt()
    state.observe(
        plausibility.values(_reading(session_energy=218.0)),
        start + timedelta(seconds=90),
    )
    state.observe(
        plausibility.values(_reading(session_energy=230.0)),
        start + timedelta(seconds=100),
    )

    row = state.summary()["wallbox energy counters never fall"]
    assert "fell" not in row["detail"]
    assert row["verdict"] is None  # one event judged, a pass


def test_a_fall_recorded_by_the_old_feeding_is_dropped_on_load() -> None:
    """A failure kept under revision 1 was judged across a run: it goes."""
    name = "wallbox energy counters never fall"
    start = datetime(2026, 11, 9, 12, tzinfo=UTC)
    state = plausibility.WallboxPlausibility()
    state.observe(plausibility.values(_reading(session_energy=1600.0)), start)
    state.observe(
        plausibility.values(_reading(session_energy=218.0)),
        start + timedelta(seconds=10),
    )
    kept = state.as_dict()
    assert kept["checks"][name]["failures"]
    kept["checks"][name]["revision"] = 1

    again = plausibility.WallboxPlausibility.from_dict(kept)
    assert "fell" not in again.summary()[name]["detail"]
    other = "wallbox control pilot against status"
    assert again.summary()[other] == state.summary()[other]


def test_the_plausibility_state_survives_a_restart() -> None:
    start = datetime(2026, 11, 9, 12, tzinfo=UTC)
    state = plausibility.WallboxPlausibility()
    for i in range(25):
        state.observe(
            plausibility.values(_reading()), start + timedelta(seconds=10 * i)
        )

    again = plausibility.WallboxPlausibility.from_dict(state.as_dict())
    assert again.summary() == state.summary()
    assert again.log == state.log
    assert again.document()["register_21313"] == state.document()["register_21313"]


def test_a_restart_logs_no_21313_change_that_did_not_happen() -> None:
    """The log is of changes: the same word after a restart is not one."""
    start = datetime(2026, 11, 9, 12, tzinfo=UTC)
    state = plausibility.WallboxPlausibility()
    state.observe(plausibility.values(_reading()), start)

    again = plausibility.WallboxPlausibility.from_dict(state.as_dict())
    again.observe(plausibility.values(_reading()), start + timedelta(seconds=10))

    assert [entry["value"] for entry in again.log] == [527]


def test_the_load_must_move_with_the_wallbox() -> None:
    start = datetime(2026, 11, 9, 12, tzinfo=UTC)
    state = plausibility.WallboxPlausibility()
    for i in range(8):
        power = 1500.0 if i % 2 == 0 else 6900.0
        state.observe(
            plausibility.values(_reading(charging_power=power), load_w=power + 400),
            start + timedelta(seconds=10 * i),
        )
    row = state.summary()["inverter load includes the wallbox"]
    assert row["verdict"] == "matched"


async def test_a_write_the_store_stopped_is_not_put_back() -> None:
    """The save before the first write fails: nothing sent, nothing to undo."""
    box = FakeWallbox()
    saves = 0

    async def fails_second(_data: dict[str, Any]) -> None:
        nonlocal saves
        saves += 1
        if saves > 1:
            raise OSError("disk full")

    run = wct.WallboxCapabilityTest(
        box,
        wct.Options(leave=True, standalone=True),
        clock=FakeClock(),
        on_snapshot=fails_second,
    )
    await run.async_run()

    assert saves == 2
    assert box.writes == []
    assert run.snapshot["touched"] == []


class _LosesOneAnswer(FakeWallbox):
    """Takes every write, and loses the answer to the first `lost` one."""

    def __init__(self, lost: tuple[int, int], **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.lost: tuple[int, int] | None = lost

    async def write(self, address: int, word: int) -> None:
        await super().write(address, word)
        if (address, word) == self.lost:
            self.lost = None
            raise ModbusTimeoutError("the answer was lost")


@pytest.mark.parametrize("check", ["start_stop", "phase_charging"])
async def test_a_stop_whose_answer_was_lost_is_followed_by_the_start(
    check: str,
) -> None:
    """The stop landed: the car must not wait for the end of the run."""
    box = _LosesOneAnswer((wct.START_STOP, wct.STOP_WORD))
    # The fallback check sits out 75 s of silence after it.
    await _run(box, current=False, fallback=True, cap_explicit=True, **{check: True})

    stop = box.writes.index((wct.START_STOP, wct.STOP_WORD))
    assert box.writes[stop + 1] == (wct.START_STOP, wct.START_WORD)
    assert len([w for w in box.writes if w == (wct.START_STOP, wct.START_WORD)]) == 2
    assert box.holding == box.original


async def test_an_offer_over_the_rating_never_outlives_its_check() -> None:
    """Its answer was lost but it landed: the phase check must not run on it."""
    box = _LosesOneAnswer((wct.OUTPUT_CURRENT, 330))
    await _run(
        box,
        current=False,
        above_rating=True,
        start_stop=True,
        max_amps=32.0,
        cap_explicit=True,
    )

    over = box.writes.index((wct.OUTPUT_CURRENT, 330))
    assert box.writes[over + 1] == (wct.OUTPUT_CURRENT, 160)
    assert box.holding == box.original


# -- the car that was charging ----------------------------------------------------


async def _stop_and_start(box: FakeWallbox, clock: FakeClock) -> wct.Outcome:
    """Run the start/stop check alone, on the clock the car sleeps by."""
    saved: list[dict[str, Any]] = []

    async def keep(data: dict[str, Any]) -> None:
        saved.append(dict(data))

    outcome = await wct.WallboxCapabilityTest(
        box,
        wct.Options(leave=True, standalone=True, current=False, start_stop=True),
        clock=clock,
        on_snapshot=keep,
    ).async_run()
    # A later restore, from the file, has to know it too.
    assert all(data["charging_at_start"] is True for data in saved)
    return outcome


async def test_a_car_that_resumes_late_is_back() -> None:
    """Later than the check itself waits, within the restore's own time."""
    clock = FakeClock()
    box = FakeWallbox(clock=clock, resumes_after_s=50.0)
    outcome = await _stop_and_start(box, clock)

    assert outcome.code == 0
    assert outcome.conditions["charge_after"] == wct.CHARGING_AGAIN
    assert not outcome.not_restored


async def test_a_car_that_never_resumes_leaves_the_house_changed() -> None:
    """The register is back and the car is not: exit 5, and what to do on site."""
    clock = FakeClock()
    box = FakeWallbox(clock=clock, resumes_after_starts=99)
    outcome = await _stop_and_start(box, clock)

    assert box.holding == box.original
    assert outcome.code == 5
    (row,) = outcome.not_restored
    assert row.address == wct.START_STOP
    assert row.detail == wct.ON_SITE
    assert outcome.conditions["charge_after"] == wct.NOT_CHARGING


async def test_a_car_back_after_one_more_start_is_no_alarm() -> None:
    """The run's start and the restore's are slept through, the third is not."""
    clock = FakeClock()
    box = FakeWallbox(clock=clock, resumes_after_starts=2)
    outcome = await _stop_and_start(box, clock)

    starts = [w for w in box.writes if w == (wct.START_STOP, wct.START_WORD)]
    assert len(starts) == 3
    assert not outcome.not_restored
    assert outcome.code == 3  # The check itself did not see it resume.


async def test_a_car_unplugged_meanwhile_is_no_alarm() -> None:
    clock = FakeClock()
    box = FakeWallbox(clock=clock, unplugs_on_stop=True)
    outcome = await _stop_and_start(box, clock)

    assert not outcome.not_restored
    assert outcome.conditions["charge_after"] == wct.UNPLUGGED


async def test_a_charge_that_ends_again_within_the_minute_is_not_back() -> None:
    """At gerd's a restored session ended 28 s after it was read back."""
    clock = FakeClock()
    status = {"n": 0}

    async def sample() -> wct.Sample:
        status["n"] += 1
        # Charging at the first look of each attempt, and not at the next.
        charging = status["n"] % 2 == 1
        return wct.Sample(3 if charging else 5, (0.0, 0.0, 0.0), None)

    async def pilot() -> int:
        return 897

    started: list[int] = []

    async def start() -> None:
        started.append(1)

    found = await wct.async_charge_is_back(sample, pilot, start, clock, 5.0)
    assert found == wct.NOT_CHARGING
    assert started == [1]


async def test_a_run_that_stopped_nothing_does_not_wait_for_the_car() -> None:
    box = FakeWallbox()
    outcome, _ = await _run(box)

    assert "charge_after" not in outcome.conditions


async def test_a_link_lost_while_watching_the_car_is_asked_again_then_exit_5() -> None:
    """Not seen charging is not back: the car was stopped by this run."""
    clock = FakeClock()

    class Deaf(FakeWallbox):
        async def read(self, space: str, address: int, count: int) -> list[int]:
            stopped = (wct.START_STOP, wct.STOP_WORD) in self.writes
            starts = self.writes.count((wct.START_STOP, wct.START_WORD))
            if space == "input" and stopped and starts >= 2:
                raise ModbusTimeoutError("no answer")
            return await super().read(space, address, count)

    outcome = await _stop_and_start(Deaf(clock=clock), clock)

    assert outcome.code == 5
    (row,) = outcome.not_restored
    assert "no answer" in row.detail


async def test_a_restore_that_fails_on_one_register_still_puts_back_the_rest() -> None:
    """An unexpected error in one register's restore is a row, not the end."""

    class _OneRestoreBreaks(wct.WallboxCapabilityTest):
        async def _restore_one(self, address: int, original: int) -> Any:
            if address == wct.OUTPUT_CURRENT:
                raise IndexError("an empty read")
            return await super()._restore_one(address, original)

    async def on_snapshot(data: dict[str, Any]) -> None:
        """Keep nothing: the run only needs somewhere to put it."""

    box = FakeWallbox()
    run = _OneRestoreBreaks(
        box,
        wct.Options(leave=True, standalone=True, start_stop=True),
        clock=FakeClock(),
        on_snapshot=on_snapshot,
    )
    outcome = await run.async_run()

    rows = {row.address: row for row in outcome.restores}
    assert not rows[wct.OUTPUT_CURRENT].restored
    assert "IndexError" in rows[wct.OUTPUT_CURRENT].detail
    assert rows[wct.START_STOP].restored
    assert outcome.code == 5
