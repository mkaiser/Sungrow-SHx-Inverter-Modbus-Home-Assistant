"""The documented-device engine against a fake device: every way a run can end.

The table here is invented -- a start/stop word, a limitation switch and its
setting, a 32-bit command register that does not read back -- so the engine is
tested apart from any device's table. A simulator cannot produce a finding;
this checks the engine, above all that the restore cannot be cut short.
"""

from __future__ import annotations

import asyncio
from collections.abc import Sequence
import dataclasses
from typing import Any

from modbus_connection import (
    IllegalDataValueError,
    ModbusConnectionError,
    ModbusTimeoutError,
    ServerDeviceBusyError,
    ServerDeviceFailureError,
)
import pytest

from sungrow_modbus.capability_test.documented import (
    CONFIRMED,
    DROPPED,
    INCONCLUSIVE,
    MATCH,
    NO_EFFECT,
    REFUSED,
    SKIPPED,
    STOPPED_BEFORE,
    STOPPED_DURING,
    Check,
    Control,
    DocumentedCapabilityTest,
    Options,
    Port,
    StartStop,
    Table,
    Write,
    followed,
    switch,
)

START, STOP = 0xCF, 0xCE
RUN, STOPPED = 0x0000, 0x8000

START_STOP = Control("start_stop", 5005)
SWITCH = Control("limit_switch", 5006, encodings=((0xAA, 0x55), (1, 0)))
SETTING = Control("limit_setting", 5007, low=0, high=1000, restore_rank=-1)
COMMAND = Control("ratio", 8004, words=2)


class FakeClock:
    """Time that passes only when the engine sleeps."""

    def __init__(self) -> None:
        """Start at zero, with nothing to call on a pause."""
        self.now = 0.0
        self.on_sleep: Any = None

    def monotonic(self) -> float:
        """Return the pretended time."""
        return self.now

    async def sleep(self, seconds: float) -> None:
        """Move time on, and let the loop run once."""
        self.now += seconds
        if self.on_sleep is not None:
            self.on_sleep()
        await asyncio.sleep(0)


class FakeDevice(Port):
    """A device that limits its output to the setting while the switch is on."""

    def __init__(self, clock: FakeClock) -> None:
        """Run at full PV, the limit off, started."""
        self.clock = clock
        self.holding: dict[int, int] = {
            5005: START,
            5006: 0x55,
            5007: 1000,
            8004: 0,
            8005: 0,
        }
        self.state = RUN
        self.rated = 5000
        self.pv = 4000
        self.writes: list[tuple[int, list[int]]] = []
        #: address -> exception raised by a write there.
        self.refuse: dict[int, Exception] = {}
        #: Writes that fail this many times before they land.
        self.fail_times: dict[int, int] = {}
        #: Ignore a start word: the device stays stopped.
        self.never_starts = False
        #: Holding reads of these addresses answer this instead.
        self.reads_as: dict[int, int] = {}
        self.stopped_at: float | None = None
        #: Called on every write, to cancel a run in the middle of it.
        self.on_write: Any = None

    async def read(self, space: str, address: int, count: int) -> list[int]:
        """Answer the holding words."""
        return [
            self.reads_as.get(a, self.holding.get(a, 0))
            for a in range(address, address + count)
        ]

    async def write(self, address: int, words: Sequence[int]) -> None:
        """Take a write, or fail it as told."""
        if self.on_write is not None:
            self.on_write(address, list(words))
        if address in self.refuse:
            raise self.refuse[address]
        if self.fail_times.get(address, 0) > 0:
            self.fail_times[address] -= 1
            raise ModbusTimeoutError("timed out")
        self.writes.append((address, list(words)))
        for offset, word in enumerate(words):
            self.holding[address + offset] = word
        if address == 5005:
            if words[0] == STOP:
                self.state = STOPPED
            elif words[0] == START and not self.never_starts:
                self.state = RUN

    def power(self) -> int:
        """Return the output: PV, limited while the switch is on."""
        if self.state != RUN:
            return 0
        if self.holding[5006] in (0xAA, 1):
            return min(self.pv, self.rated * self.holding[5007] // 1000)
        return self.pv


async def _sample(port: Any) -> dict[str, Any]:
    return {"state": port.state, "power": port.power()}


def _half_of_now(snapshot, sample) -> int:
    return max(0, min(1000, int(sample["power"] / 5000 * 1000 / 2)))


TABLE = Table(
    device="fake",
    sample=_sample,
    checks=(
        Check(
            name="limit_readback",
            writes=(switch(SWITCH, True), Write(SETTING, lambda snap, s: 500)),
        ),
        Check(
            name="limit_effect",
            gate=lambda s: None if s["power"] > 1000 else "too little power to judge",
            writes=(switch(SWITCH, True), Write(SETTING, _half_of_now)),
            effect=followed("power", lambda w: w["limit_setting"] * 5, tolerance=100),
        ),
        Check(
            name="start_stop",
            start_stop=StartStop(
                START_STOP,
                start=START,
                stop=STOP,
                is_stopped=lambda s: s["state"] == STOPPED,
                is_running=lambda s: s["state"] == RUN,
            ),
        ),
        Check(name="ratio", writes=(Write(COMMAND, lambda snap, s: 70000),)),
    ),
)

ALL = frozenset({"limit_readback", "limit_effect", "start_stop", "ratio"})


def _run(
    device: FakeDevice,
    clock: FakeClock,
    checks=ALL,
    leave=True,
    kept=None,
    simulated=False,
) -> DocumentedCapabilityTest:
    kept = kept if kept is not None else []

    async def keep(snapshot: dict[str, Any]) -> None:
        kept.append(
            {
                "raw": dict(snapshot["raw"]),
                "touched": list(snapshot["touched"]),
                "stopped_at": snapshot["stopped_at"],
            }
        )

    return DocumentedCapabilityTest(
        device,
        TABLE,
        Options(leave=leave, checks=checks, simulated=simulated),
        clock=clock,
        on_snapshot=keep,
    )


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def device(clock: FakeClock) -> FakeDevice:
    return FakeDevice(clock)


def _verdicts(outcome) -> dict[str, str]:
    return {step.name: step.verdict for step in outcome.steps}


async def test_a_full_run_measures_and_puts_everything_back(device, clock) -> None:
    before = dict(device.holding)
    outcome = await _run(device, clock).async_run()

    verdicts = _verdicts(outcome)
    assert verdicts["limit_readback"] == MATCH
    assert verdicts["limit_effect"] == CONFIRMED
    assert verdicts["start_stop"] == CONFIRMED
    assert verdicts["ratio"] == MATCH
    assert outcome.code == 0
    assert device.holding == before
    assert device.state == RUN
    assert outcome.not_restored == ()
    # A 32-bit value, low word first: 70000 is 0x0001_1170.
    assert (8004, [0x1170, 0x0001]) in device.writes


async def test_a_run_against_a_simulator_says_so(device, clock) -> None:
    stamped = await _run(device, clock, simulated=True).async_run()
    assert "simulator" in stamped.conditions["simulated"]
    assert "simulated" not in (await _run(device, clock).async_run()).conditions


async def test_a_dry_run_writes_nothing(device, clock) -> None:
    outcome = await _run(device, clock, leave=False).async_run()
    assert device.writes == []
    assert outcome.code == 0
    assert "dry_run" in outcome.conditions


async def test_nothing_is_written_without_a_snapshot_keeper(device, clock) -> None:
    run = DocumentedCapabilityTest(
        device, TABLE, Options(leave=True, checks=ALL), clock=clock
    )
    outcome = await run.async_run()
    assert device.writes == []
    assert outcome.code == 2


async def test_the_snapshot_is_kept_before_the_first_write(device, clock) -> None:
    kept: list[dict] = []
    seen_at_first_write: list[int] = []

    def first(address, words) -> None:
        if not seen_at_first_write:
            seen_at_first_write.append(len(kept))

    device.on_write = first
    await _run(device, clock, kept=kept).async_run()
    assert seen_at_first_write[0] >= 1
    assert kept[0]["raw"]["limit_setting"] == 1000


async def test_a_failing_store_stops_the_write_it_was_to_precede(device, clock) -> None:
    async def broken(snapshot) -> None:
        raise OSError("disk full")

    run = DocumentedCapabilityTest(
        device, TABLE, Options(leave=True, checks=ALL), clock=clock, on_snapshot=broken
    )
    outcome = await run.async_run()
    assert device.writes == []
    assert outcome.code == 2


async def test_the_device_s_own_encoding_is_written(device, clock) -> None:
    device.holding[5006] = 0  # documented as 0 off, 1 on
    await _run(device, clock, checks=frozenset({"limit_readback"})).async_run()
    assert (5006, [1]) in device.writes
    assert device.holding[5006] == 0
    assert all(words != [0xAA] for _a, words in device.writes)


async def test_a_switch_word_in_no_known_encoding_is_not_written(device, clock) -> None:
    device.holding[5006] = 0x1234
    outcome = await _run(
        device, clock, checks=frozenset({"limit_readback"})
    ).async_run()
    assert _verdicts(outcome)["limit_readback"] == SKIPPED
    assert all(address != 5006 for address, _ in device.writes)


async def test_the_setting_goes_back_before_the_switch(device, clock) -> None:
    await _run(device, clock, checks=frozenset({"limit_readback"})).async_run()
    back = [address for address, words in device.writes][-2:]
    assert back == [5007, 5006]


async def test_a_refused_write_is_an_answer_and_the_rest_goes_back(
    device, clock
) -> None:
    device.refuse[5007] = IllegalDataValueError(message="illegal data value")
    outcome = await _run(
        device, clock, checks=frozenset({"limit_readback"})
    ).async_run()
    assert _verdicts(outcome)["limit_readback"] == REFUSED
    assert device.holding[5006] == 0x55


async def test_a_dropped_write_is_not_a_refusal(device, clock) -> None:
    device.fail_times[5007] = 1
    outcome = await _run(
        device, clock, checks=frozenset({"limit_readback"})
    ).async_run()
    assert _verdicts(outcome)["limit_readback"] == DROPPED
    assert device.holding[5006] == 0x55
    assert device.holding[5007] == 1000


async def test_a_busy_answer_is_not_a_refusal(device, clock) -> None:
    """0x06 is an exception response that says nothing about the register."""
    device.refuse[5007] = ServerDeviceBusyError(message="busy")
    outcome = await _run(
        device, clock, checks=frozenset({"limit_readback"})
    ).async_run()
    assert _verdicts(outcome)["limit_readback"] == DROPPED


async def test_a_stop_watched_through_lost_reads_is_inconclusive(device, clock) -> None:
    """Not seen stopped, with nothing read, is no evidence it did not stop."""

    async def lost_while_stopped(port: Any) -> dict[str, Any]:
        if port.state == STOPPED:
            raise ModbusTimeoutError("no answer")
        return await _sample(port)

    run = _run(device, clock, checks=frozenset({"start_stop"}))
    run.table = dataclasses.replace(TABLE, sample=lost_while_stopped)
    outcome = await run.async_run()
    assert _verdicts(outcome)["start_stop"] == INCONCLUSIVE
    assert device.state == RUN
    assert not outcome.not_restored


async def test_a_restore_that_fails_first_is_tried_again(device, clock) -> None:
    run = _run(device, clock, checks=frozenset({"limit_readback"}))

    def drop_restores(address, words) -> None:
        if words == [0x55]:
            device.fail_times[5006] = 2
            device.on_write = None

    device.on_write = drop_restores
    outcome = await run.async_run()
    assert device.holding[5006] == 0x55
    assert outcome.code == 0
    assert {r.control: r.attempts for r in outcome.restores}["limit_switch"] == 3


async def test_a_word_that_will_not_go_back_is_code_5(device, clock) -> None:
    run = _run(device, clock, checks=frozenset({"limit_readback"}))

    def refuse_restore(address, words) -> None:
        if words == [0x55]:
            device.refuse[5006] = ModbusConnectionError("gone")

    device.on_write = refuse_restore
    outcome = await run.async_run()
    assert outcome.code == 5
    assert [r.control for r in outcome.not_restored] == ["limit_switch"]


async def test_a_device_that_never_starts_again_is_code_5(device, clock) -> None:
    device.never_starts = True
    outcome = await _run(device, clock, checks=frozenset({"start_stop"})).async_run()
    assert outcome.code == 5
    assert "not_running" in outcome.conditions
    starts = [w for a, w in device.writes if a == 5005 and w == [START]]
    # Sent again while it stays stopped, until the deadline.
    assert len(starts) > 2


async def test_a_dropped_stop_still_sends_the_start(device, clock) -> None:
    # The stop lands, but the answer is lost: the device is stopped.
    original = device.write

    async def lost_answer(address, words) -> None:
        await original(address, words)
        if words == [STOP]:
            raise ModbusTimeoutError("no answer")

    device.write = lost_answer  # type: ignore[method-assign]
    outcome = await _run(device, clock, checks=frozenset({"start_stop"})).async_run()
    assert device.state == RUN
    assert outcome.code in (0, 3)
    assert not outcome.not_restored


async def test_a_refused_stop_still_gets_its_start_and_claims_nothing(
    device, clock
) -> None:
    """The start is one harmless write on a device that never stopped."""
    asked: list[list[int]] = []
    device.on_write = lambda address, words: asked.append(words)
    device.refuse[5005] = IllegalDataValueError(message="illegal data value")
    outcome = await _run(device, clock, checks=frozenset({"start_stop"})).async_run()
    assert _verdicts(outcome)["start_stop"] == REFUSED
    assert asked == [[STOP], [START]]
    assert outcome.restores == ()
    assert outcome.code == 3


async def test_a_stop_refused_and_carried_out_is_started_again(device, clock) -> None:
    """Through a dongle a refusal can be the dongle's, with the stop gone out.

    This engine does not know its transport, so it does not take a refused
    stop for a device that runs on: stopped, with the snapshot dropped and no
    start sent, was how an SG behind a WiNet-S would have been left.
    """
    original = device.write

    async def refused_and_done(address, words) -> None:
        await original(address, words)
        if words == [STOP]:
            raise IllegalDataValueError(message="illegal data value")

    device.write = refused_and_done  # type: ignore[method-assign]
    outcome = await _run(device, clock, checks=frozenset({"start_stop"})).async_run()
    assert _verdicts(outcome)["start_stop"] == REFUSED
    assert device.state == RUN
    assert not outcome.not_restored


async def test_a_stop_refused_and_never_running_again_is_code_5(device, clock) -> None:
    original = device.write

    async def refused_and_done(address, words) -> None:
        await original(address, words)
        if words == [STOP]:
            raise IllegalDataValueError(message="illegal data value")

    device.write = refused_and_done  # type: ignore[method-assign]
    device.never_starts = True
    outcome = await _run(device, clock, checks=frozenset({"start_stop"})).async_run()
    assert device.state == STOPPED
    assert outcome.code == 5


async def test_a_dongles_own_0x04_is_not_a_refusal(device, clock) -> None:
    """0x04 is what a busy WiNet-S answers for itself (`model.SETTLES_NOTHING`)."""
    device.refuse[5007] = ServerDeviceFailureError(message="server device failure")
    outcome = await _run(
        device, clock, checks=frozenset({"limit_readback"})
    ).async_run()
    assert _verdicts(outcome)["limit_readback"] == DROPPED


async def test_start_stop_only_from_running_and_the_start_word(device, clock) -> None:
    device.holding[5005] = STOP
    outcome = await _run(device, clock, checks=frozenset({"start_stop"})).async_run()
    assert _verdicts(outcome)["start_stop"] == SKIPPED
    assert device.writes == []


async def test_too_little_power_is_inconclusive_never_no_effect(device, clock) -> None:
    device.pv = 300
    outcome = await _run(device, clock, checks=frozenset({"limit_effect"})).async_run()
    assert _verdicts(outcome)["limit_effect"] == INCONCLUSIVE
    assert device.writes == []


async def test_a_limit_the_device_ignores_is_no_effect(device, clock) -> None:
    device.rated = 10**9  # the setting changes nothing it produces
    outcome = await _run(device, clock, checks=frozenset({"limit_effect"})).async_run()
    assert _verdicts(outcome)["limit_effect"] == NO_EFFECT
    assert device.holding[5006] == 0x55


async def test_a_word_the_device_already_holds_is_never_written(device, clock) -> None:
    """Only a word that changes the device is written, so touched means moved.

    The rest of the check still runs: an SG's limitation switch is often on
    already, and its setting is what the check is about.
    """
    device.holding[5006] = 0xAA  # the switch already on
    kept: list[dict[str, Any]] = []
    outcome = await _run(
        device, clock, checks=frozenset({"limit_readback"}), kept=kept
    ).async_run()
    assert _verdicts(outcome)["limit_readback"] == MATCH
    assert [address for address, _ in device.writes] == [5007, 5007]
    assert all("limit_switch" not in snap["touched"] for snap in kept)
    assert device.holding[5006] == 0xAA
    assert device.holding[5007] == 1000
    assert outcome.code == 0


async def test_a_check_with_nothing_to_change_writes_nothing(device, clock) -> None:
    device.holding[5006] = 0xAA
    device.holding[5007] = 500
    outcome = await _run(
        device, clock, checks=frozenset({"limit_readback"})
    ).async_run()
    assert _verdicts(outcome)["limit_readback"] == SKIPPED
    assert device.writes == []


async def test_unconsented_checks_do_not_run_or_count(device, clock) -> None:
    outcome = await _run(device, clock, checks=frozenset()).async_run()
    assert device.writes == []
    assert outcome.code == 0
    assert set(_verdicts(outcome).values()) == {SKIPPED}


async def test_a_cancellation_during_the_restore_goes_on_once_it_is_done(
    device, clock
) -> None:
    """Cancelled only in its restore, the run finishes it and is then cancelled.

    Home Assistant waits for a cancelled run; one that returned normally would
    go on into its ledger and document while Home Assistant is stopping.
    """
    run = _run(device, clock, checks=frozenset({"limit_readback"}))
    started = asyncio.Event()
    restore = run._restore

    async def slow_restore() -> None:
        started.set()
        await asyncio.sleep(0.01)
        await restore()

    run._restore = slow_restore  # type: ignore[method-assign]
    task = asyncio.ensure_future(run.async_run())
    await started.wait()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert device.holding[5006] == 0x55
    assert device.holding[5007] == 1000


async def test_cancelled_again_and_again_the_restore_still_finishes(
    device, clock
) -> None:
    """Cancelled on every pause from the stop on, the start still goes out.

    The shield holds until the restore is done, however often the run is
    cancelled meanwhile.
    """
    run = _run(device, clock, checks=frozenset({"start_stop"}))
    task = asyncio.ensure_future(run.async_run())
    cancels = 0

    def cancel() -> None:
        nonlocal cancels
        if device.state == STOPPED:
            cancels += 1
            task.cancel()
            # It boots only after the shield has taken five, so the start is
            # sent again under cancellation, as a slow inverter needs.
            device.never_starts = cancels < 5

    device.never_starts = True
    clock.on_sleep = cancel
    with pytest.raises(asyncio.CancelledError):
        await task
    assert cancels > 3
    assert device.state == RUN
    assert device.holding[5005] == START


async def test_a_kept_snapshot_is_put_back_by_a_later_run(device, clock) -> None:
    device.holding[5006] = 0xAA
    device.holding[5007] = 300
    device.state = STOPPED
    later = DocumentedCapabilityTest(device, TABLE, clock=clock)
    later.load_snapshot(
        {
            "raw": {"limit_switch": 0x55, "limit_setting": 1000, "start_stop": START},
            "touched": ["limit_switch", "limit_setting", "start_stop"],
            "stopped_at": 12.0,
        }
    )
    outcome = await later.async_restore()
    assert device.holding[5006] == 0x55
    assert device.holding[5007] == 1000
    assert device.state == RUN
    assert outcome.code == 0


async def test_a_setting_put_back_by_its_switch_counts_as_back(device, clock) -> None:
    """An SG refuses 1100 % as a write but resets the setting to it at switch-off.

    The setting goes back first and fails; once the switch is off the device
    holds 1100 again, and the restore's read finds it back: no code 5.
    """
    device.holding[5007] = 1100
    original = device.write

    async def sg_like(address, words) -> None:
        if address == 5007 and words[0] > 1000:
            raise IllegalDataValueError(message="illegal data value")
        await original(address, words)
        if address == 5006 and words[0] == 0x55:
            device.holding[5007] = 1100

    device.write = sg_like  # type: ignore[method-assign]
    outcome = await _run(
        device, clock, checks=frozenset({"limit_readback"})
    ).async_run()
    assert device.holding[5006] == 0x55
    assert device.holding[5007] == 1100
    assert outcome.not_restored == ()
    assert outcome.code == 0
    rows = {r.control: r for r in outcome.restores}
    assert rows["limit_setting"].restored


@pytest.mark.parametrize("working_saves", [1, 2])
async def test_a_stop_that_was_never_sent_leaves_no_alarm(
    device, clock, working_saves
) -> None:
    """The store fails right before the stop: nothing sent, nothing to undo."""
    saves = 0

    async def fails_later(_snapshot) -> None:
        nonlocal saves
        saves += 1
        if saves > working_saves:
            raise OSError("disk full")

    run = DocumentedCapabilityTest(
        device,
        TABLE,
        Options(leave=True, checks=frozenset({"start_stop"})),
        clock=clock,
        on_snapshot=fails_later,
    )
    outcome = await run.async_run()
    assert saves > working_saves
    assert device.writes == []
    assert outcome.code == 2
    assert outcome.not_restored == ()


async def test_a_write_that_was_never_sent_is_not_put_back(device, clock) -> None:
    saves = 0

    async def fails_second(_snapshot) -> None:
        nonlocal saves
        saves += 1
        if saves > 1:
            raise OSError("disk full")

    run = DocumentedCapabilityTest(
        device,
        TABLE,
        Options(leave=True, checks=frozenset({"limit_readback"})),
        clock=clock,
        on_snapshot=fails_second,
    )
    outcome = await run.async_run()
    assert device.writes == []
    assert outcome.code == 2


async def test_a_stop_cancelled_before_it_is_sent_leaves_no_alarm(
    device, clock
) -> None:
    """Cancelled while the snapshot is kept: no stop went out, so no code 5.

    `stopped_at` is set before that save and only a guard took it back, so
    the restore reported a device that may still be stopped.
    """

    async def cancelled(snapshot) -> None:
        if snapshot["stopped_at"] is not None:
            raise asyncio.CancelledError

    run = DocumentedCapabilityTest(
        device,
        TABLE,
        Options(leave=True, checks=frozenset({"start_stop"})),
        clock=clock,
        on_snapshot=cancelled,
    )
    with pytest.raises(asyncio.CancelledError):
        await run.async_run()
    assert device.writes == []
    assert run._run.snapshot["stopped_at"] is None
    assert 5 not in run._run.codes


async def test_one_control_s_restore_failing_does_not_end_the_restore(
    device, clock
) -> None:
    """An unexpected error putting one control back is a row, and the rest go back."""
    run = _run(device, clock, checks=frozenset({"limit_readback"}))
    real, restore = run._restore_one, run._restore
    restoring = False

    async def breaks_on_the_setting(control, original):
        if restoring and control.name == "limit_setting":
            raise IndexError("an empty read")
        return await real(control, original)

    async def the_final_restore() -> None:
        nonlocal restoring
        restoring = True
        # As a check that died midway leaves it: both still to go back.
        run._run.snapshot["touched"][:] = ["limit_switch", "limit_setting"]
        device.holding[5006], device.holding[5007] = 0xAA, 500
        await restore()

    run._restore_one = breaks_on_the_setting  # type: ignore[method-assign]
    run._restore = the_final_restore  # type: ignore[method-assign]
    outcome = await run.async_run()

    assert outcome.code == 5
    assert [row.control for row in outcome.not_restored] == ["limit_setting"]
    assert device.holding[5006] == 0x55, "the switch still went back"


async def test_a_link_lost_after_a_check_ran_is_not_nothing_ran(device, clock) -> None:
    """Code 1 says nothing ran; a check that ran and was put back is not that."""
    run = _run(device, clock, checks=frozenset({"limit_readback", "limit_effect"}))
    real = run._apply
    calls = 0

    async def lost_on_the_second(*args, **kwargs):
        nonlocal calls
        calls += 1
        if calls == 2:
            # The first check ran and went back: nothing is touched now.
            run._run.snapshot["touched"].clear()
            raise ModbusTimeoutError("the link dropped")
        return await real(*args, **kwargs)

    run._apply = lost_on_the_second  # type: ignore[method-assign]
    outcome = await run.async_run()

    assert outcome.code == 3


async def test_a_stop_ends_the_run_at_its_next_check_with_everything_back(
    device, clock
) -> None:
    """Home Assistant's stop: the check under way finishes, the rest are left out.

    What the first check wrote goes back as always, and no check after it
    writes; the ones left out are no try, so auto repeat asks for them again.
    """
    run = _run(device, clock)
    before = dict(device.holding)
    device.on_write = lambda _address, _words: run.request_stop()

    outcome = await run.async_run()

    verdicts = _verdicts(outcome)
    assert verdicts["limit_readback"] == MATCH
    left_out = [step for step in outcome.steps if step.name != "limit_readback"]
    assert [step.name for step in left_out] == ["limit_effect", "start_stop", "ratio"]
    assert all(step.verdict == SKIPPED and not step.tried for step in left_out)
    assert all(step.detail == STOPPED_BEFORE for step in left_out)
    assert outcome.conditions["stopped"] is True
    assert outcome.not_restored == ()
    assert device.holding == before
    assert {address for address, _words in device.writes} == {5006, 5007}


async def test_a_stop_during_a_watch_ends_it_and_judges_nothing(device, clock) -> None:
    """Home Assistant's stop gives 20 s, less than one watch: no verdict, no try."""
    run = _run(device, clock)
    before = dict(device.holding)
    asked: list[float] = []

    def stop_in_the_watch() -> None:
        if not asked and device.holding[5006] == 0xAA and run._run.steps:
            asked.append(clock.now)
            run.request_stop()

    clock.on_sleep = stop_in_the_watch

    outcome = await run.async_run()

    assert asked, "the limit's watch was reached"
    assert clock.now - asked[0] < 10
    (row,) = [step for step in outcome.steps if step.name == "limit_effect"]
    assert (row.verdict, row.detail, row.tried) == (SKIPPED, STOPPED_DURING, False)
    assert outcome.not_restored == ()
    assert device.holding == before


async def test_a_stop_asked_before_the_run_writes_nothing(device, clock) -> None:
    run = _run(device, clock)
    run.request_stop()

    outcome = await run.async_run()

    assert device.writes == []
    assert outcome.conditions["stopped"] is True
    assert set(_verdicts(outcome).values()) == {SKIPPED}
