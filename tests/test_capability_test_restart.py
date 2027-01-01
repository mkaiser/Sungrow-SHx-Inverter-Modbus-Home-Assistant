"""The capability test's restart: an inverter it stopped is never left stopped."""

from __future__ import annotations

import asyncio
from typing import Any

from modbus_connection import (
    IllegalDataAddressError,
    IllegalDataValueError,
    ModbusConnectionError,
    ModbusTimeoutError,
    ServerDeviceBusyError,
)
from modbus_connection.mock import MockModbusUnit
import pytest

from sungrow_modbus import SungrowInverter
from sungrow_modbus.capability_test import (
    DROPPED,
    INCONCLUSIVE,
    REFUSED,
    SKIPPED,
    STOPPED,
    CapabilityTest,
    Options,
    Snapshot,
)

from .capability_run_helpers import CHARGE_ADDRESS, CHARGE_POWER, charge_probe, runner
from .conftest import FakeClock

# -- the restart -------------------------------------------------------------


@pytest.fixture
def restartable(full_unit: MockModbusUnit) -> MockModbusUnit:
    """Return a device that stops and starts when register 13000 is written.

    The holding side of 13000 is Start/Stop and the input side of the same
    address is the running state -- two tables, two address spaces, one number.
    A mock that did not mirror one onto the other would let the restart phase
    pass without ever proving it can tell a stopped inverter from a hung link.
    """

    def obey(event: Any) -> None:
        if event.address != 12999:
            return
        word = event.values[0]
        full_unit.input[12999] = 0x0008 if word == 0xCE else 0x0000

    full_unit.on_write(obey)
    return full_unit


async def test_a_restart_is_measured_and_the_inverter_comes_back(
    restartable: MockModbusUnit,
) -> None:
    """Three timings this project has never had, and one guarantee it needs."""
    inverter = SungrowInverter(restartable)
    await inverter.async_update()
    run = CapabilityTest(inverter, options=Options(restart=True), clock=FakeClock())

    outcome = await run.async_run()

    assert outcome.restart is not None
    assert outcome.restart.stopped_after is not None
    assert outcome.restart.running_after is not None
    assert outcome.restart.settings_survived is True
    assert restartable.input[12999] == 0x0000
    assert run.snapshot.stopped_at is None


async def test_the_stop_is_saved_before_it_is_sent(
    restartable: MockModbusUnit,
) -> None:
    """A run that dies after the stop is known by the snapshot saved before it.

    Home Assistant's shutdown guard is armed by this save as well, so without
    it a restart of Home Assistant leaves the inverter off.
    """
    inverter = SungrowInverter(restartable)
    await inverter.async_update()
    saved: list[float | None] = []
    at_the_stop: list[float | None] = []

    async def keep(snapshot: Snapshot) -> None:
        saved.append(snapshot.stopped_at)

    def note(event: Any) -> None:
        if event.address == 12999 and event.values[0] == 0xCE:
            at_the_stop.append(saved[-1])

    restartable.on_write(note)
    run = CapabilityTest(
        inverter,
        options=Options(restart=True),
        clock=FakeClock(),
        on_snapshot=keep,
    )

    await run.async_run()

    assert len(at_the_stop) == 1
    assert at_the_stop[0] is not None


async def test_a_stopped_run_records_the_rest_and_never_restarts(
    restartable: MockModbusUnit,
) -> None:
    """Stop: every check left is recorded as stopped, and the inverter stays on."""
    inverter = SungrowInverter(restartable)
    await inverter.async_update()

    def stop_after_the_first_write(_fraction: float, label: str) -> None:
        if ", writing " in label:
            run.request_stop()

    run = CapabilityTest(
        inverter,
        options=Options(restart=True),
        clock=FakeClock(),
        on_progress=stop_after_the_first_write,
    )

    outcome = await run.async_run()

    assert outcome.restart is None
    assert restartable.holding.get(12999) is None, "no stop command went out"
    assert run.conditions["stopped"] is True
    first, *rest = outcome.probes
    assert first.detail != STOPPED, "what was measured is kept"
    assert rest
    # A skip carries its reason as the detail, as "out of time" does.
    assert {probe.detail for probe in rest} == {STOPPED}


async def test_a_run_that_ended_on_a_lost_link_never_stops_the_inverter(
    restartable: MockModbusUnit,
) -> None:
    """The stop word does not go out over the link that has just failed the run.

    Stopped over a link that drops again, the inverter stays stopped until the
    link returns. The settings still go back: that is the restore, not this.
    """
    inverter = SungrowInverter(restartable)
    await inverter.async_update()
    run = CapabilityTest(inverter, options=Options(restart=True), clock=FakeClock())

    async def lost() -> list[Any]:
        raise ModbusTimeoutError("no answer")

    run._effects = lost  # type: ignore[method-assign]

    outcome = await run.async_run()

    assert outcome.code == 1
    assert "TimeoutError" in outcome.conditions["failed"]
    assert run.snapshot.values, "the restart was not skipped for want of a snapshot"
    assert outcome.restart is None
    assert restartable.holding.get(12999) is None, "no stop command went out"
    assert "no restart: the run ended on a lost link" in run.unestablished


async def test_a_restart_already_measured_is_left_out(
    restartable: MockModbusUnit,
) -> None:
    """`Options.skip` names the restart once a kept run measured it."""
    inverter = SungrowInverter(restartable)
    await inverter.async_update()
    run = CapabilityTest(
        inverter,
        options=Options(restart=True, skip=frozenset({"restart"})),
        clock=FakeClock(),
    )

    outcome = await run.async_run()

    assert outcome.restart is None
    assert restartable.holding.get(12999) is None
    assert "restart" in run.conditions["skipped_established"]


async def test_the_inverter_is_never_left_stopped(restartable: MockModbusUnit) -> None:
    """`async_ensure_running` is what a shutdown hook and a repair flow both call.

    It is deliberately callable out of band, because the run that stopped the
    inverter is exactly the thing that may not be around to start it again.
    """
    inverter = SungrowInverter(restartable)
    await inverter.async_update()
    run = CapabilityTest(inverter, clock=FakeClock())
    restartable.input[12999] = 0x0008
    run.snapshot.stopped_at = 1.0

    assert await run.async_ensure_running() is True
    assert restartable.input[12999] == 0x0000
    assert run.snapshot.stopped_at is None


async def test_a_run_without_consent_never_writes_the_stop_register(
    restartable: MockModbusUnit,
) -> None:
    """The one register that turns an inverter off stays out of the walk."""
    inverter = SungrowInverter(restartable)
    await inverter.async_update()
    run = CapabilityTest(inverter, clock=FakeClock())

    outcome = await run.async_run()

    assert outcome.restart is None
    assert restartable.holding.get(12999) is None


async def _restart_only(unit: MockModbusUnit) -> tuple[CapabilityTest, Any]:
    inverter = SungrowInverter(unit)
    await inverter.async_update()
    run = CapabilityTest(
        inverter,
        options=Options(restart=True, restart_only=True),
        clock=FakeClock(),
    )
    return run, await run.async_run()


async def test_a_refused_stop_is_reported_and_leaves_nothing_stopped(
    restartable: MockModbusUnit,
) -> None:
    """The stop never landed, so there is nothing to start and nothing to wait for."""
    restartable.fail_write(12999, IllegalDataValueError(message="refused"))

    run, outcome = await _restart_only(restartable)

    assert outcome.restart is not None
    assert outcome.restart.verdict == SKIPPED
    assert "the stop" in (outcome.restart.detail or "")
    assert run.snapshot.stopped_at is None
    # Never stopped: the running state was never written, and reads Running.
    assert restartable.input.get(12999, 0x0000) == 0x0000


async def test_a_stop_a_dongle_refused_still_gets_its_start(
    full_unit: MockModbusUnit,
) -> None:
    """Through a WiNet-S a 0x04 has landed: the stop may have, so start it."""
    full_unit.fail_read(
        6099, IllegalDataAddressError(message="exception 0x02"), register_type="input"
    )

    def obey(event: Any) -> None:
        if event.address != 12999:
            return
        word = event.values[0]
        full_unit.input[12999] = 0x0008 if word == 0xCE else 0x0000
        if word == 0xCE:
            raise IllegalDataValueError(message="refused, and taken")

    full_unit.on_write(obey)

    run, outcome = await _restart_only(full_unit)

    assert run.direct is False
    assert outcome.restart is not None
    assert outcome.restart.verdict == DROPPED
    assert "the start was sent" in (outcome.restart.detail or "")
    assert full_unit.input[12999] == 0x0000  # running again
    assert outcome.code != 5


async def test_a_stop_whose_answer_was_lost_still_gets_its_start(
    full_unit: MockModbusUnit,
) -> None:
    """The stop landed and its answer never came: the inverter is started anyway.

    Read as "not stopped", no start went out and the inverter stayed stopped
    with no exit 5.
    """
    lost = [True]

    def obey(event: Any) -> None:
        if event.address != 12999:
            return
        word = event.values[0]
        full_unit.input[12999] = 0x0008 if word == 0xCE else 0x0000
        if word == 0xCE and lost[0]:
            lost[0] = False
            raise ModbusConnectionError("the answer was lost")

    full_unit.on_write(obey)

    _run, outcome = await _restart_only(full_unit)

    assert outcome.restart is not None
    assert outcome.restart.verdict == DROPPED
    assert "the start was sent" in (outcome.restart.detail or "")
    assert full_unit.input[12999] == 0x0000  # running again
    assert outcome.code != 5


async def test_an_inverter_already_asleep_is_not_stopped(
    restartable: MockModbusUnit,
) -> None:
    """The run emptied the pack after dark, and the inverter went to standby.

    Stopped and started there it stays in standby, which read as an inverter
    that did not come back: exit 5 for a house nothing was left changed in.
    """
    inverter = SungrowInverter(restartable)
    await inverter.async_update()
    run = CapabilityTest(
        inverter,
        options=Options(restart=True, restart_only=True),
        clock=FakeClock(),
    )
    preflight = run._preflight

    async def asleep_afterwards() -> None:
        await preflight()
        restartable.input[12999] = 0x0008

    run._preflight = asleep_afterwards  # type: ignore[method-assign]

    outcome = await run.async_run()

    assert outcome.restart is None
    assert restartable.holding.get(12999) is None, "no stop command went out"
    assert run.snapshot.stopped_at is None
    assert outcome.code != 5
    assert any("already in Standby" in line for line in outcome.unestablished)


async def test_an_inverter_waiting_in_standby_did_not_drop_the_link(
    full_unit: MockModbusUnit,
) -> None:
    """Every poll answered, so the result names the state rather than the link.

    Still exit 5: the run stopped an inverter that ran, and it does not run.
    """

    def obey(event: Any) -> None:
        if event.address == 12999:
            full_unit.input[12999] = 0x0002 if event.values[0] == 0xCE else 0x0008

    full_unit.on_write(obey)

    run, outcome = await _restart_only(full_unit)

    assert outcome.restart is not None
    assert outcome.restart.verdict == INCONCLUSIVE
    assert "last reported Standby" in (outcome.restart.detail or "")
    assert outcome.code == 5
    assert run.snapshot.stopped_at is not None


async def test_an_inverter_that_never_reports_stopped_is_inconclusive(
    full_unit: MockModbusUnit,
) -> None:
    """The stop was taken but 12999 never left Running: not evidence of a stop."""
    _run, outcome = await _restart_only(full_unit)

    assert outcome.restart is not None
    assert outcome.restart.stopped_after is None
    assert outcome.restart.verdict == INCONCLUSIVE
    assert "never reported a stopped state" in (outcome.restart.detail or "")


async def test_a_setting_the_restart_did_not_keep_is_reported(
    restartable: MockModbusUnit,
) -> None:
    """The inverter came back with a different charge maximum: say so."""

    def forget(event: Any) -> None:
        if event.address == 12999 and event.values[0] != 0xCE:
            restartable.holding[CHARGE_ADDRESS] = 123

    restartable.on_write(forget)
    _run, outcome = await _restart_only(restartable)

    assert outcome.restart is not None
    assert outcome.restart.running_after is not None
    assert outcome.restart.settings_survived is False


async def test_a_setting_never_put_back_is_not_blamed_on_the_restart(
    restartable: MockModbusUnit,
) -> None:
    """A control the restore could not put back differed before the stop."""
    moved: list[bool] = []

    async def change_it(_snapshot: Any) -> None:
        if not moved:
            moved.append(True)
            restartable.holding[CHARGE_ADDRESS] = 123
            restartable.fail_write(
                CHARGE_ADDRESS, IllegalDataValueError(message="refused")
            )

    inverter = SungrowInverter(restartable)
    await inverter.async_update()
    run = CapabilityTest(
        inverter,
        options=Options(restart=True, restart_only=True),
        clock=FakeClock(),
        on_snapshot=change_it,
    )
    outcome = await run.async_run()

    assert moved
    assert any(not row.restored for row in outcome.restores)
    assert outcome.restart is not None
    assert outcome.restart.running_after is not None
    assert outcome.restart.settings_survived is True


async def test_a_schedule_setting_the_restart_did_not_keep_is_reported(
    restartable: MockModbusUnit,
) -> None:
    """Every snapshotted component is read after the restart, not only one.

    The forced-charging schedule is its own component; compared from its
    pre-stop cache it would always read as having survived.
    """
    days = 33208  # holding 33209, forced_charging_days_raw
    # The schedule answers, off, every window unused.
    restartable.holding.update({**dict.fromkeys(range(33207, 33219), 0), 33207: 0x55})

    def forget(event: Any) -> None:
        if event.address == 12999 and event.values[0] != 0xCE:
            restartable.holding[days] = 1 - restartable.holding.get(days, 0)

    restartable.on_write(forget)
    inverter = SungrowInverter(restartable)
    await inverter.async_update()
    run = CapabilityTest(
        inverter,
        options=Options(restart=True, restart_only=True, charge_window=True),
        clock=FakeClock(),
    )
    outcome = await run.async_run()

    assert "forced_charging_days_raw" in run.snapshot.values
    assert outcome.restart is not None
    assert outcome.restart.settings_survived is False


async def test_an_inverter_that_runs_but_never_generates_says_so(
    restartable: MockModbusUnit,
) -> None:
    """Running again is not generating again: at dusk it may never be."""

    def dusk(event: Any) -> None:
        if event.address == 12999 and event.values[0] == 0xCE:
            restartable.input[5016] = 0
            restartable.input[5017] = 0

    restartable.on_write(dusk)
    _run, outcome = await _restart_only(restartable)

    assert outcome.restart is not None
    assert outcome.restart.running_after is not None
    assert outcome.restart.generating_after is None


async def test_an_old_snapshot_without_words_is_restored_by_its_value(
    full_unit: MockModbusUnit,
) -> None:
    """A snapshot saved before raw words were kept is judged by the decoded value."""
    run = runner(full_unit)
    run.snapshot.raw = {}
    run.direct = True
    run._transport_checked = True
    full_unit.holding[CHARGE_ADDRESS] = 500  # 5000 W: already where it was

    restores = await run.async_restore()

    row = next(row for row in restores if row.field == CHARGE_POWER)
    assert row.restored
    assert row.attempts == 0


# -- the restart's failure paths: the inverter must never be left stopped ----


async def _stuck(run: CapabilityTest, words: list[int | None]) -> None:
    """Make the running state read as `words`, then whatever the last one was."""
    polls = iter(words)
    last = words[-1]

    async def reads() -> int | None:
        return next(polls, last)

    run._running_word = reads  # type: ignore[method-assign]


async def test_a_start_that_is_still_stopped_a_minute_later_is_sent_again(
    full_unit: MockModbusUnit,
) -> None:
    """Lost rather than slow: a stopped state after the wait earns one more send."""
    from sungrow_modbus.capability_test import (
        RESTART_POLL,
        RESTART_RESEND_AFTER,
        RUNNING_STATES_STOPPED,
    )

    sends: list[int] = []
    full_unit.on_write(
        lambda event: sends.append(event.values[0]) if event.address == 12999 else None
    )
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = runner(full_unit)
    stopped = min(RUNNING_STATES_STOPPED)
    still_stopped = int(RESTART_RESEND_AFTER / RESTART_POLL) + 2
    await _stuck(run, [stopped] * still_stopped + [0x0000])

    assert await run.async_ensure_running() is True
    assert sends.count(0xCF) == 2


async def test_a_state_nobody_documented_is_not_sent_the_start_again(
    full_unit: MockModbusUnit,
) -> None:
    """Only a state that still reads a stop earns another start command."""
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = CapabilityTest(inverter, clock=FakeClock())
    full_unit.input[12999] = 0x7777
    starts: list[int] = []
    full_unit.on_write(
        lambda event: starts.append(event.values[0]) if event.address == 12999 else None
    )

    assert await run.async_ensure_running() is False

    assert starts == [0xCF]
    assert run.code == 5


async def test_a_night_boot_waiting_in_standby_is_not_sent_the_start_again(
    full_unit: MockModbusUnit,
) -> None:
    """Key stop, then minutes of Standby, then Starting: one start, as at gerd's."""
    from sungrow_modbus.capability_test import RESTART_POLL

    sends: list[int] = []
    full_unit.on_write(
        lambda event: sends.append(event.values[0]) if event.address == 12999 else None
    )
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = runner(full_unit)
    standby = int(279 / RESTART_POLL)
    await _stuck(run, [0x0002, *[0x0008] * standby, 0x0020, 0x0020, 0x0040])

    assert await run.async_ensure_running() is True
    assert sends.count(0xCF) == 1


async def test_an_inverter_that_never_comes_back_ends_the_run_in_exit_5(
    full_unit: MockModbusUnit,
) -> None:
    """Exit 5 is the one code that means the house was left changed.

    Here it was: the inverter is stopped and will not report running. The
    snapshot keeps the time it was stopped, so the repair flow can say so.
    """
    from sungrow_modbus.capability_test import RUNNING_STATES_STOPPED

    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = runner(full_unit)
    run.snapshot.stopped_at = 1.0
    await _stuck(run, [min(RUNNING_STATES_STOPPED)])

    assert await run.async_ensure_running() is False
    assert run.code == 5
    assert run.snapshot.stopped_at == 1.0


async def test_a_link_that_stays_down_after_a_stop_is_not_read_as_running(
    full_unit: MockModbusUnit,
) -> None:
    """During a stop the inverter may drop the link; that is not "running"."""
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = runner(full_unit)
    full_unit.fail_requests(ModbusConnectionError("stopped and gone"))

    assert await run._running_word() is None
    assert await run.async_ensure_running() is False
    assert run.code == 5


async def test_a_refused_start_command_is_still_watched_for(
    full_unit: MockModbusUnit,
) -> None:
    """The refusal is logged and the wait goes on: it may have started anyway."""
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = runner(full_unit)
    full_unit.fail_write(12999, IllegalDataValueError(message="refused"))
    await _stuck(run, [0x0000])

    assert await run.async_ensure_running() is True


@pytest.mark.parametrize(
    ("error", "expected"),
    [
        (IllegalDataValueError(message="refused"), REFUSED),
        (
            ModbusConnectionError("Connection lost before response was received"),
            DROPPED,
        ),
        (ServerDeviceBusyError(message="busy"), DROPPED),
        (TimeoutError("no answer"), DROPPED),
        (OSError("reset"), DROPPED),
    ],
    ids=["refused", "connection-lost", "busy", "timeout", "reset"],
)
async def test_a_restore_write_says_whether_it_was_refused_or_lost(
    full_unit: MockModbusUnit, error: Exception, expected: str
) -> None:
    """A refusal is the device's answer; a dropped write says nothing about it."""
    run = runner(full_unit)
    full_unit.fail_write(CHARGE_ADDRESS, error)

    assert await run._write_word(charge_probe(), 500) == expected


async def test_a_dry_run_restore_writes_nothing(full_unit: MockModbusUnit) -> None:
    run = runner(full_unit, dry_run=True)
    writes: list[Any] = []
    full_unit.on_write(writes.append)

    assert await run._write_word(charge_probe(), 500) is None
    assert writes == []


async def test_a_stop_the_store_prevented_leaves_no_stopped_mark(
    restartable: MockModbusUnit,
) -> None:
    """A failed save stops the stop, so nothing may say the inverter is off.

    And it ends nothing else: the run is complete and restored by then, and
    raising would lose its report, which a terminal then calls a run that
    never connected.
    """
    inverter = SungrowInverter(restartable)
    await inverter.async_update()
    words: list[int] = []

    async def fails_at_the_stop(snapshot: Snapshot) -> None:
        if snapshot.stopped_at is not None:
            raise OSError("the store is full")

    def note(event: Any) -> None:
        if event.address == 12999:
            words.append(event.values[0])

    restartable.on_write(note)
    run = CapabilityTest(
        inverter,
        options=Options(restart=True),
        clock=FakeClock(),
        on_snapshot=fails_at_the_stop,
    )

    outcome = await run.async_run()

    assert outcome.restart is None
    assert outcome.restores
    assert any("store is full" in line for line in outcome.unestablished)
    assert 0xCE not in words
    assert run.snapshot.stopped_at is None


async def test_a_store_that_fails_as_the_stop_is_touched_still_reports(
    restartable: MockModbusUnit,
) -> None:
    """The second save before the stop, marking 13000 touched, stops it too.

    Raised from inside the write before, it ended a complete, restored run
    without its report.
    """
    inverter = SungrowInverter(restartable)
    await inverter.async_update()
    words: list[int] = []

    async def fails_at_the_touch(snapshot: Snapshot) -> None:
        if "start_stop" in (snapshot.touched or ()):
            raise OSError("the store is full")

    def note(event: Any) -> None:
        if event.address == 12999:
            words.append(event.values[0])

    restartable.on_write(note)
    run = CapabilityTest(
        inverter,
        options=Options(restart=True),
        clock=FakeClock(),
        on_snapshot=fails_at_the_touch,
    )

    outcome = await run.async_run()

    assert outcome.restart is None
    assert any("store is full" in line for line in outcome.unestablished)
    assert 0xCE not in words
    assert run.snapshot.stopped_at is None


async def test_a_cancellation_while_the_stop_is_on_the_wire_keeps_it_marked(
    full_unit: MockModbusUnit,
) -> None:
    """The stop landed and the run was cancelled before its answer came.

    Cleared, a reload at that moment left an inverter stopped with no repair:
    Home Assistant keeps only what the run says is still out.
    """

    def obey(event: Any) -> None:
        if event.address != 12999:
            return
        full_unit.input[12999] = 0x0008 if event.values[0] == 0xCE else 0x0000
        if event.values[0] == 0xCE:
            raise asyncio.CancelledError

    full_unit.on_write(obey)
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = CapabilityTest(
        inverter, options=Options(restart=True, restart_only=True), clock=FakeClock()
    )

    with pytest.raises(asyncio.CancelledError):
        await run.async_run()

    assert full_unit.input[12999] == 0x0008  # stopped
    assert run.snapshot.stopped_at is not None
    assert "start_stop" in (run.snapshot.touched or ())
