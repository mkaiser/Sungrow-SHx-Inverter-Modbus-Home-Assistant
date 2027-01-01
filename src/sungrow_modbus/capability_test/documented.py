"""A capability test for a device whose controls a protocol document describes.

The hybrid's capability test (`engine.py`) is built around the hybrid's map,
and the wallbox's (`wallbox/capability_test.py`) around one disputed scale. An
SG, an iHomeManager and a Logger each document a handful of controls -- a
start/stop word, a limitation switch and its setting, a forced charge. This
engine runs **a table**: the
device's `Control`s, the `Check`s that write them, and a `sample` that reads
what the device is doing. A device is a table and a few effect observers, and
there is one restore to get right, not three.

**What keeps it safe, in the order it matters:**

* *Writes need leave* (`Options.leave`), and each check its own consent
  (`Options.checks`): without both a check records that it was not run.
* *A snapshot is flushed before the first write* (`on_snapshot`). Without the
  means to keep one nothing is written, and a flush that fails stops the write
  it was to precede.
* *A word is written in the encoding the device read.* A switch documented as
  0/1 that reads 0xAA/0x55 (the iHomeManager's 8028) is written 0xAA/0x55; a
  snapshot word in no known encoding is not understood, and its control is not
  written at all.
* *Only a word that changes the device is written.* A write of the word the
  snapshot found is not sent, so every control the restore puts back is one
  the run moved.
* *The restore* follows `.wiki/wiki/concepts/capability-test-restore.md`.
  It runs in `finally`, behind a shield that holds **until it is done**, however
  often the run is cancelled; it writes each snapshot word back by the table's
  `restore_rank` and then newest first, checks it by a fresh read, tries again,
  and a word not put back is code 5. A start/stop control that was stopped is
  started again and waited for, and one not seen running is code 5 too.
  Nothing in the restore flushes the snapshot, so a flush that fails cannot
  leave the fields after it unrestored.
* *A stop write that drops still sends the start.* Whether the stop landed is
  not known, so the device is treated as stopped until it is seen running.
* *A stop ends the run at its next check* (`request_stop`), as the hybrid's
  engine does: the check under way ends its watch and is put back, every check left
  is recorded as stopped, and the restore runs in full as always. Home
  Assistant's stop asks it (`write_owner.async_test_owns_writes`), so the
  restore runs while the link is still open.

Nothing here talks to Home Assistant, opens a file or prints.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Mapping, Sequence
from dataclasses import dataclass, field
import logging
from typing import Any, NamedTuple, Protocol

from modbus_connection import ModbusError, ModbusExceptionError, ServerDeviceBusyError

from .. import simulated
from ..model import SETTLES_NOTHING
from ..shield import shielded
from .records import Clock, RealClock
from .thresholds import (
    RESTART_DWELL,
    RESTART_POLL,
    RESTART_RESEND_AFTER,
    RESTART_RUNNING_DEADLINE,
    RESTART_STOP_DEADLINE,
)
from .verdicts import (
    CONFIRMED,
    DROPPED,
    INCONCLUSIVE,
    MATCH,
    NO_EFFECT,
    OFF_BY,
    REFUSED,
    SEVERITY,
    SKIPPED,
)

_LOGGER = logging.getLogger(__name__)

#: Whatever a read or a write can raise. Only a `ModbusExceptionError` is the
#: device answering; a timeout or a lost session is no answer
#: (`.wiki/wiki/concepts/failed-read-is-not-refusal.md`).
LOST = (ModbusError, TimeoutError, OSError)

#: How many times a restore writes a word before it says the house is changed.
RESTORE_ATTEMPTS = 5
RESTORE_PAUSE = 3.0

#: How long an effect is watched after its write, and how often it is read.
SETTLE_SECONDS = 30.0
SAMPLE_INTERVAL = 5.0

#: What a run that wrote nothing reports.
DRY_RUN = "dry run: the plan resolved, and nothing was written"

#: What a check left out because the run was asked to stop reports.
STOPPED_BEFORE = "the run was asked to stop before this check"

#: What the check under way reports when the run was asked to stop.
STOPPED_DURING = "the run was asked to stop during this check"

#: Longest a check's wait goes on after the run was asked to stop.
STOP_POLL = 1.0

#: One reading of the device: named values, whatever the table decodes.
Sample = Mapping[str, Any]


class Port(Protocol):
    """What the driver gives a run: reads and writes on one open session."""

    async def read(self, space: str, address: int, count: int) -> list[int]:
        """Read words on the open session. Raises, never guesses."""

    async def write(self, address: int, words: Sequence[int]) -> None:
        """Write one or more holding words. Raises `ModbusError` when refused."""


@dataclass(frozen=True)
class Control:
    """One documented holding register, or a 32-bit pair, that a check may write."""

    name: str
    #: Protocol address (`addresses.reg` of the document's register number).
    address: int
    #: 1 for U16/S16, 2 for a 32-bit value.
    words: int = 1
    #: For a 32-bit value: whether the low word comes first (the Logger's and
    #: the iHomeManager's order).
    low_word_first: bool = True
    #: For a switch: each pair is (on, off) in one encoding the device may use.
    #: Empty for a setting.
    encodings: tuple[tuple[int, int], ...] = ()
    #: The documented range of a setting, inclusive; `high` None is the
    #: largest value the control's words hold.
    low: int = 0
    high: int | None = None
    #: Restored in ascending rank, newest first within a rank. The iHomeManager
    #: puts its EMS mode back before the forced charge's command and power.
    restore_rank: int = 0

    @property
    def ceiling(self) -> int:
        """The largest value a write may give this control."""
        return self.high if self.high is not None else (1 << (16 * self.words)) - 1

    def value(self, words: Sequence[int]) -> int:
        """Return the value these words hold."""
        if self.words == 1:
            return words[0]
        low, high = (
            (words[0], words[1]) if self.low_word_first else (words[1], words[0])
        )
        return (high << 16) | low

    def encode(self, value: int) -> list[int]:
        """Return the words a value is written as."""
        if self.words == 1:
            return [value & 0xFFFF]
        low, high = value & 0xFFFF, (value >> 16) & 0xFFFF
        return [low, high] if self.low_word_first else [high, low]

    def encoding_of(self, word: int) -> tuple[int, int] | None:
        """Return the (on, off) pair a switch's word belongs to, or None."""
        for pair in self.encodings:
            if word in pair:
                return pair
        return None


@dataclass(frozen=True)
class StartStop:
    """A start/stop word and how to tell the device's state from a sample."""

    control: Control
    start: int
    stop: int
    is_stopped: Callable[[Sample], bool]
    is_running: Callable[[Sample], bool]


class Write(NamedTuple):
    """One write a check makes: which control, and the value to give it."""

    control: Control
    #: (the snapshot's values by control name, the sample before) -> value, or
    #: None when nothing safe can be chosen, which skips the check.
    choose: Callable[[Mapping[str, int], Sample], int | None]


class Verdict(NamedTuple):
    """What an effect observer found."""

    verdict: str
    detail: str


#: (samples before, samples after, the values written by control name) -> verdict.
Effect = Callable[[Sequence[Sample], Sequence[Sample], Mapping[str, int]], Verdict]

#: (samples before, samples after the restore, the values written) -> why the
#: device did not come back, or None where it did.
Released = Callable[[Sequence[Sample], Sequence[Sample], Mapping[str, int]], str | None]


@dataclass(frozen=True)
class Check:
    """One thing a run may do: write some controls, and judge what happens.

    A check with `writes` and no `effect` is a readback; with an `effect` the
    device's behaviour is watched for `settle` seconds and judged, and its
    controls are put back before the next check starts. With `released`
    too, a CONFIRMED is watched for `settle` seconds more after the restore
    and kept only if the device comes back: what else moved it, the sun
    behind a cloud, would not lift with the restore. A check with
    `start_stop` stops the device and starts it again.

    A check with `setup` first brings the device to where it can be judged
    (an iHomeManager's battery paused, so that the sun reaches the grid):
    those writes are made, watched for `setup_settle` seconds, and `ready`
    asked of the last sample, which `writes` are then chosen from and the
    effect judged against. The setup stays while the restore of `writes` is
    watched, and goes back after it.
    """

    name: str
    #: Why it cannot run now, from the sample before it, or None to go ahead.
    #: A check that cannot be judged now is INCONCLUSIVE, never NO_EFFECT.
    gate: Callable[[Sample], str | None] = lambda _sample: None
    setup: tuple[Write, ...] = ()
    setup_settle: float = SETTLE_SECONDS
    #: Why the setup did not bring the device where it can be judged, or None.
    ready: Callable[[Sample], str | None] = lambda _sample: None
    writes: tuple[Write, ...] = ()
    effect: Effect | None = None
    released: Released | None = None
    settle: float = SETTLE_SECONDS
    start_stop: StartStop | None = None


@dataclass(frozen=True)
class Table:
    """A device's documented controls and the checks run on them."""

    device: str
    checks: tuple[Check, ...]
    #: Reads what the device is doing, from the port. Raises on a lost link.
    sample: Callable[[Port], Awaitable[Sample]]
    #: Whether a 0x04 to a write is the device's own answer. It is where
    #: nothing stands between (an iHomeManager refused 8031 that way while
    #: 8028 was off); behind a WiNet-S it is also what the busy dongle says
    #: for itself (`model.SETTLES_NOTHING`), so by default it settles nothing.
    own_failure_answer: bool = False

    def controls(self, names: frozenset[str] | None = None) -> dict[str, Control]:
        """Return every control the named checks (all by default) may write."""
        found: dict[str, Control] = {}
        for check in self.checks:
            if names is not None and check.name not in names:
                continue
            for write in (*check.setup, *check.writes):
                found[write.control.name] = write.control
            if check.start_stop is not None:
                found[check.start_stop.control.name] = check.start_stop.control
        return found


@dataclass(frozen=True)
class Options:
    """What a run has been given leave to do."""

    #: Write at all. False is a dry run: the plan resolves, nothing is sent.
    leave: bool = False
    #: The checks the owner consented to, by name. Nothing else runs.
    checks: frozenset[str] = frozenset()
    #: Checks earlier runs established, left out of this one (auto repeat,
    #: *skip completed tests*). Recorded as such, not as unconsented.
    skip: frozenset[str] = frozenset()
    #: Checks tried `attempts.MAX_ATTEMPTS` times without settling,
    #: left out of a run started for another (`documented_ledger.given_up`),
    #: as the hybrid's `Options.futile`.
    futile: frozenset[str] = frozenset()
    #: Stamp the result as evidence about nothing: the device is a simulator
    #: (`sungrow_modbus.simulated`).
    simulated: bool = False


class Step(NamedTuple):
    """One check: what it found, and why."""

    name: str
    verdict: str
    detail: str
    #: Whether this run tried it against the device: False only where the
    #: moment (a gate, a device not running), a lost reading, the owner's
    #: consent or an earlier run kept it out. A control whose read the device
    #: refused was tried. A device whose own state leaves
    #: no safe value was tried. A verdict alone does not say, because an unmet
    #: gate is INCONCLUSIVE too; auto repeat counts only tries
    #: (`attempts.MAX_ATTEMPTS`).
    tried: bool = True


class RestoreResult(NamedTuple):
    """One control put back, and whether it is seen back."""

    control: str
    original: int
    restored: bool
    attempts: int
    detail: str


class Outcome(NamedTuple):
    """Everything one run established, and what it left."""

    code: int
    steps: tuple[Step, ...]
    restores: tuple[RestoreResult, ...]
    conditions: dict[str, Any]

    @property
    def not_restored(self) -> tuple[RestoreResult, ...]:
        """Anything the house still carries: code 5. Reported first, always."""
        return tuple(row for row in self.restores if not row.restored)


class Guard(Exception):
    """The run cannot go on; carries the code it ends with."""

    def __init__(self, code: int, reason: str) -> None:
        """Say which code and why."""
        super().__init__(reason)
        self.code = code
        self.reason = reason


@dataclass
class _Run:
    """What one run has written and found, kept apart from the table."""

    snapshot: dict[str, Any] = field(
        default_factory=lambda: {"raw": {}, "touched": [], "stopped_at": None}
    )
    steps: list[Step] = field(default_factory=list)
    restores: list[RestoreResult] = field(default_factory=list)
    conditions: dict[str, Any] = field(default_factory=dict)
    codes: list[int] = field(default_factory=lambda: [0])


class DocumentedCapabilityTest:
    """One run of a table against one device. Construct it, call `async_run`."""

    def __init__(
        self,
        port: Port,
        table: Table,
        options: Options | None = None,
        *,
        clock: Clock | None = None,
        on_snapshot: Callable[[dict[str, Any]], Awaitable[None]] | None = None,
        on_step: Callable[[str], None] | None = None,
    ) -> None:
        """Bind a port and a table; nothing is read or written until `async_run`."""
        self.port = port
        self.table = table
        self.options = options or Options()
        self.clock: Clock = clock or RealClock()
        self._on_snapshot = on_snapshot
        self._on_step = on_step
        self._run = _Run()
        #: Controls whose snapshot read came back an exception response.
        self._refused_reads: set[str] = set()
        self._stopped = False

    # -- state ---------------------------------------------------------------

    def request_stop(self) -> None:
        """Ask the run to end at its next check, then put everything back.

        The check under way ends its watch and puts its controls back; each
        check after it is recorded as stopped rather than run. The restore
        never asks, so it runs in full as always. Home Assistant's stop leaves
        20 s for all of it, less than one watch takes.
        """
        self._stopped = True

    @property
    def stopped(self) -> bool:
        """Whether somebody asked this run to end early."""
        return self._stopped

    @property
    def snapshot(self) -> dict[str, Any]:
        """The words this run found and the controls it touched, as kept."""
        return self._run.snapshot

    @property
    def code(self) -> int:
        """The worst code so far, by `SEVERITY`."""
        return max(self._run.codes, key=SEVERITY.index)

    def _worst(self, code: int) -> None:
        self._run.codes.append(code)

    def _step(self, label: str) -> None:
        if self._on_step is not None:
            self._on_step(label)

    def _record(
        self,
        name: str,
        verdict: str,
        detail: str,
        *,
        counts: bool = True,
        tried: bool | None = None,
    ) -> None:
        """Keep a step; one that measured nothing makes the run code 3.

        `tried` defaults to whether the verdict is anything but SKIPPED.
        """
        self._run.steps.append(
            Step(name, verdict, detail, verdict != SKIPPED if tried is None else tried)
        )
        if counts and verdict in (
            SKIPPED,
            INCONCLUSIVE,
            DROPPED,
            NO_EFFECT,
            OFF_BY,
            REFUSED,
        ):
            self._worst(3)

    def _controls(self) -> dict[str, Control]:
        return self.table.controls()

    # -- the run ---------------------------------------------------------------

    async def async_run(self) -> Outcome:
        """Run the consented checks and put everything back, whatever happens."""
        if self.options.simulated:
            self._run.conditions["simulated"] = simulated.MEANS
        try:
            await self._preflight()
            if not self.options.leave:
                self._run.conditions["dry_run"] = DRY_RUN
            else:
                for check in self.table.checks:
                    if check.name in self.options.skip:
                        self._record(
                            check.name,
                            SKIPPED,
                            "established by an earlier run",
                            counts=False,
                        )
                        continue
                    if check.name in self.options.futile:
                        self._record(
                            check.name,
                            SKIPPED,
                            "tried by earlier runs without settling, so left out",
                            counts=False,
                        )
                        continue
                    if check.name not in self.options.checks:
                        self._record(
                            check.name, SKIPPED, "not consented to", counts=False
                        )
                        continue
                    if self._stopped:
                        # Not the device's answer, nor the moment's: no try.
                        self._record(check.name, SKIPPED, STOPPED_BEFORE, tried=False)
                        continue
                    await self._check(check)
        except Guard as guard:
            self._worst(guard.code)
            self._run.conditions["guard"] = guard.reason
        except LOST as err:
            _LOGGER.warning(
                "%s capability test: lost the device: %s", self.table.device, err
            )
            # 1 is "nothing ran": not after a check that ran and was put back.
            ran = self._run.snapshot["touched"] or self._run.steps
            self._worst(3 if ran else 1)
            self._run.conditions["guard"] = f"the device stopped answering: {err}"
        finally:
            await shielded(self._restore(), f"{self.table.device} capability test")
        if self._stopped:
            self._run.conditions["stopped"] = True
        return Outcome(
            self.code,
            tuple(self._run.steps),
            tuple(self._run.restores),
            self._run.conditions,
        )

    async def async_restore(self) -> Outcome:
        """Put back a snapshot a driver kept from a run that died, and report it."""
        await shielded(self._restore(), f"{self.table.device} capability test")
        return Outcome(
            self.code,
            tuple(self._run.steps),
            tuple(self._run.restores),
            self._run.conditions,
        )

    def load_snapshot(self, snapshot: Mapping[str, Any]) -> None:
        """Take back a kept snapshot, so `async_restore` can put it back."""
        raw = {str(name): int(word) for name, word in snapshot.get("raw", {}).items()}
        self._run.snapshot = {
            "raw": raw,
            "touched": [str(name) for name in snapshot.get("touched", [])],
            "stopped_at": snapshot.get("stopped_at"),
        }

    # -- preflight -------------------------------------------------------------

    async def _preflight(self) -> None:
        self._step("snapshot")
        wanted = self.table.controls(
            self.options.checks if self.options.leave else None
        )
        for name, control in wanted.items():
            try:
                words = await self.port.read("holding", control.address, control.words)
            except LOST as err:
                # Never write what could not be read: the check that needs it
                # is skipped, and the run goes on with the rest.
                self._run.conditions.setdefault("unreadable", {})[name] = (
                    f"{type(err).__name__}: {err}"
                )
                if isinstance(err, ModbusExceptionError) and not isinstance(
                    err, ServerDeviceBusyError
                ):
                    self._refused_reads.add(name)
                continue
            self._run.snapshot["raw"][name] = control.value(words)
        try:
            sample = await self.table.sample(self.port)
        except LOST as err:
            raise Guard(1, f"could not read the device: {err}") from err
        self._run.conditions["before"] = dict(sample)
        self._run.conditions["snapshot"] = dict(self._run.snapshot["raw"])
        if self.options.leave:
            if self._on_snapshot is None:
                raise Guard(2, "writes need a snapshot callback to keep the snapshot")
            await self._flush()

    async def _flush(self) -> None:
        """Keep the snapshot. Raises: a write it was to precede must not happen."""
        assert self._on_snapshot is not None
        try:
            await self._on_snapshot(self._run.snapshot)
        except Exception as err:  # the caller's store; any failure stops the write
            _LOGGER.exception(
                "%s capability test: snapshot not kept", self.table.device
            )
            raise Guard(2, f"the snapshot could not be kept: {err}") from err

    # -- one check -------------------------------------------------------------

    async def _apply(
        self,
        check: Check,
        writes: Sequence[Write],
        sample: Sample,
        values: dict[str, int],
        held: list[str],
    ) -> bool:
        """Make `writes` in order; on a failure record it, put back, and say False."""
        everything = [w.control for w in (*check.setup, *check.writes)]
        for write in writes:
            value = write.choose(self._run.snapshot["raw"], sample)
            if value is None:
                # The device's own state, not the moment: a try.
                self._record(
                    check.name,
                    SKIPPED,
                    f"no safe value for {write.control.name}",
                    tried=True,
                )
                await self._put_back(everything)
                return False
            values[write.control.name] = value
            if self._holds(write.control, value):
                # Not sent: only a word that changes the device is ever
                # written, so everything touched was moved.
                held.append(write.control.name)
                continue
            verdict = await self._write_and_read(write.control, value)
            if verdict is not None:
                self._record(check.name, verdict[0], verdict[1], tried=True)
                await self._put_back(everything)
                return False
        return True

    async def _check(self, check: Check) -> None:
        self._step(check.name)
        needed = [write.control for write in (*check.setup, *check.writes)]
        if check.start_stop is not None:
            needed.append(check.start_stop.control)
        missing = [c.name for c in needed if c.name not in self._run.snapshot["raw"]]
        if missing:
            # A read the device refused is its answer, and a try: auto repeat
            # gives up after `attempts.MAX_ATTEMPTS` of them rather than start a run
            # every hour for a check that cannot run (an SG15RT-P2 through a
            # WiNet-S2 refused 5007 and 5008 on 19 runs in 26 hours). A lost
            # read is the moment, and no try.
            self._record(
                check.name,
                SKIPPED,
                f"not read before: {', '.join(missing)}",
                tried=any(name in self._refused_reads for name in missing),
            )
            return
        before = await self.table.sample(self.port)
        if self._stopped:
            self._record(check.name, SKIPPED, STOPPED_BEFORE, tried=False)
            return
        if (reason := check.gate(before)) is not None:
            self._record(check.name, INCONCLUSIVE, reason, tried=False)
            return
        if check.start_stop is not None:
            await self._start_stop(check, check.start_stop, before)
            return
        everything = [w.control for w in (*check.setup, *check.writes)]
        values: dict[str, int] = {}
        if check.setup:
            prepared: list[str] = []
            if not await self._apply(check, check.setup, before, values, prepared):
                return
            before = (await self._watch(check.setup_settle))[-1]
            if await self._ended_by_stop(check.name, everything):
                return
            if (reason := check.ready(before)) is not None:
                # Something was written, or the setup was already in place: a try.
                self._record(check.name, INCONCLUSIVE, reason, tried=True)
                await self._put_back(everything)
                return
        held: list[str] = []
        if not await self._apply(check, check.writes, before, values, held):
            return
        if len(held) == len(check.writes):
            self._record(
                check.name,
                SKIPPED,
                "the device already holds what the check writes",
                tried=True,
            )
            await self._put_back(everything)
            return
        if check.effect is None:
            self._record(
                check.name,
                MATCH,
                ", ".join(
                    f"{name} {'already held' if name in held else 'read back'} {value}"
                    for name, value in values.items()
                ),
            )
            await self._put_back(everything)
            return
        after = await self._watch(check.settle)
        if await self._ended_by_stop(check.name, everything):
            return
        if (moved := await self._moved_meanwhile(check.writes, values)) is not None:
            self._record(check.name, INCONCLUSIVE, moved)
            await self._put_back(everything)
            return
        found = check.effect([before], after, values)
        if found.verdict != CONFIRMED or check.released is None:
            self._record(check.name, found.verdict, found.detail)
            await self._put_back(everything)
            return
        # Put back first, then watch: the restore never waits on a judgement.
        # The setup stays, so what the writes moved can come back without it.
        await self._put_back([w.control for w in check.writes])
        try:
            lifted = await self._watch(check.settle)
        except LOST as err:
            doubt: str | None = f"the device did not read after the restore: {err}"
        else:
            doubt = check.released([before], lifted, values)
        finally:
            await self._put_back(everything)
        if self._stopped:
            self._record(check.name, SKIPPED, STOPPED_DURING, tried=False)
            return
        if doubt is not None:
            found = Verdict(INCONCLUSIVE, f"{found.detail}; {doubt}")
        self._record(check.name, found.verdict, found.detail)

    async def _ended_by_stop(self, name: str, controls: Sequence[Control]) -> bool:
        """Whether the run was asked to stop: then put back, and judge nothing.

        A watch cut short is no measurement and no try.
        """
        if not self._stopped:
            return False
        self._record(name, SKIPPED, STOPPED_DURING, tried=False)
        await self._put_back(controls)
        return True

    async def _wait(self, seconds: float) -> None:
        """Wait inside a check, or until the run is asked to stop."""
        while seconds > 0 and not self._stopped:
            step = min(seconds, STOP_POLL)
            await self.clock.sleep(step)
            seconds -= step

    async def _moved_meanwhile(
        self, writes: Sequence[Write], values: Mapping[str, int]
    ) -> str | None:
        """Why a written value no longer stands after the watch, or None.

        Another writer -- the owner's automation, an energy manager -- may set
        the same control while the device is watched; what it then does is
        that writer's doing, not the check's. At bleughb's SG5.0RS an
        automation that limits export moved 5008 from 23 % to 26 % around a
        run whose 11.2 % limit was then judged to have done nothing, while the
        pair's recording shows the output following every limit the
        automation set (`.wiki/raw/bleughb-sg-limit-recording-2026-12-26.md`).
        A control whose read is lost says nothing either way.
        """
        for write in writes:
            control = write.control
            wrote = values[control.name]
            held = await self._held(control)
            if held is not None and held != wrote:
                return (
                    f"{control.name} read {held} after the watch, not the {wrote} "
                    "written: another writer changed it, so the effect is not "
                    "the check's"
                )
        return None

    async def _watch(self, seconds: float) -> list[Sample]:
        """Read the device for `seconds`, so the session never goes quiet.

        Ends early once the run is asked to stop (`_ended_by_stop`).
        """
        samples: list[Sample] = []
        end = self.clock.monotonic() + seconds
        while True:
            samples.append(await self.table.sample(self.port))
            if self._stopped or self.clock.monotonic() >= end:
                return samples
            await self._wait(SAMPLE_INTERVAL)
            if self._stopped:
                return samples

    async def _touch(self, control: Control) -> None:
        """Record that `control` is about to be written, and keep that first."""
        touched: list[str] = self._run.snapshot["touched"]
        if control.name not in touched:
            touched.append(control.name)
            try:
                await self._flush()
            except Guard:
                # The write is not sent, so there is nothing to put back.
                touched.remove(control.name)
                raise

    async def _send(self, control: Control, value: int) -> str | None:
        """Write one value. Returns REFUSED or DROPPED on failure, None on success."""
        await self._touch(control)
        try:
            await self.port.write(control.address, control.encode(value))
        except SETTLES_NOTHING as err:
            # 0x06, ask me later, and 0x04, which a busy WiNet-S answers for
            # itself: an exception response that says nothing about the
            # register, so no refusal. The write may have been carried out.
            if self.table.own_failure_answer and not isinstance(
                err, ServerDeviceBusyError
            ):
                self._run.conditions.setdefault("refusals", {})[control.name] = str(err)
                return REFUSED
            self._run.conditions.setdefault("refusals", {})[control.name] = (
                f"{type(err).__name__}: {err}"
            )
            return DROPPED
        except ModbusExceptionError as err:
            self._run.conditions.setdefault("refusals", {})[control.name] = str(err)
            return REFUSED
        except LOST as err:
            self._run.conditions.setdefault("refusals", {})[control.name] = (
                f"{type(err).__name__}: {err}"
            )
            return DROPPED
        return None

    async def _held(self, control: Control) -> int | None:
        """Read what a control holds now: twice, the second answer kept.

        On the session that wrote, where a first read can still be the answer
        to an earlier request.
        """
        try:
            await self.port.read("holding", control.address, control.words)
            words = await self.port.read("holding", control.address, control.words)
        except LOST:
            return None
        return control.value(words)

    def _holds(self, control: Control, value: int) -> bool:
        """Whether the device still holds `value` as the snapshot found it."""
        return (
            control.name not in self._run.snapshot["touched"]
            and value == self._run.snapshot["raw"][control.name]
        )

    async def _write_and_read(
        self, control: Control, value: int
    ) -> tuple[str, str] | None:
        """Write and read back. Returns (verdict, detail) unless it matched."""
        if not control.low <= value <= control.ceiling:
            return SKIPPED, f"{value} is outside {control.name}'s documented range"
        if (failed := await self._send(control, value)) is not None:
            return failed, f"{control.name}: the write of {value} was {failed}"
        held = await self._held(control)
        if held is None:
            return DROPPED, f"{control.name}: wrote {value}, the readback was lost"
        if held != value:
            return OFF_BY, f"{control.name}: wrote {value}, read back {held}"
        return None

    # -- start and stop --------------------------------------------------------

    async def _start_stop(self, check: Check, spec: StartStop, before: Sample) -> None:
        """Stop the device, see it stopped, start it, see it running."""
        held = self._run.snapshot["raw"][spec.control.name]
        if held != spec.start:
            self._record(
                check.name,
                SKIPPED,
                f"{spec.control.name} reads {held:#x}, not the start word",
            )
            return
        if not spec.is_running(before):
            self._record(
                check.name, INCONCLUSIVE, "the device is not running", tried=False
            )
            return
        # Kept before the stop goes out: a run that dies after it leaves a
        # snapshot that says the device may be stopped.
        self._run.snapshot["stopped_at"] = self.clock.monotonic()
        try:
            await self._flush()
            await self._touch(spec.control)
        except BaseException:
            # The stop was not sent, a cancellation included: a device that
            # runs on is no alarm.
            self._run.snapshot["stopped_at"] = None
            raise
        stop_failed = await self._send(spec.control, spec.stop)
        if stop_failed == REFUSED:
            # A refusal is an answer, but this engine does not know its
            # transport, and a dongle can refuse a stop it carried out. So the
            # start goes out all the same: on a device that never stopped it
            # is one harmless write. Nothing is left to undo only once the
            # device was seen running; until then the restore owes the start.
            if await self._ensure_running(spec) is not None:
                self._run.snapshot["touched"].remove(spec.control.name)
            self._record(check.name, REFUSED, "the stop word was refused")
            return
        stopped_in, read = await self._until(spec.is_stopped, RESTART_STOP_DEADLINE)
        await self.clock.sleep(RESTART_DWELL)
        running_in = await self._ensure_running(spec)
        if running_in is None:
            # Code 5 already: the restore tries the start again.
            self._record(
                check.name,
                INCONCLUSIVE,
                ("stopped, " if stopped_in is not None else "")
                + "and not seen running again",
            )
            return
        if stopped_in is None:
            # Not seen stopped is an answer only where the device was read
            # and the stop is known to have gone out.
            answered = read and stop_failed is None
            self._record(
                check.name,
                NO_EFFECT if answered else DROPPED if stop_failed else INCONCLUSIVE,
                "the device was not seen stopped"
                + (" (the stop write dropped)" if stop_failed else "")
                + ("" if read else " (no sample read while it was watched)"),
            )
            return
        self._record(
            check.name,
            CONFIRMED,
            f"stopped after {stopped_in:.0f} s, "
            f"running {running_in:.0f} s after the start",
        )

    async def _until(
        self, condition: Callable[[Sample], bool], deadline: float
    ) -> tuple[float | None, bool]:
        """Seconds until a sample meets `condition`, or None at the deadline.

        With whether any sample read at all: a deadline passed on lost reads
        saw nothing, which is not the condition failing.
        """
        start = self.clock.monotonic()
        read = False
        while self.clock.monotonic() - start < deadline:
            try:
                sample = await self.table.sample(self.port)
            except LOST:
                pass
            else:
                read = True
                if condition(sample):
                    return self.clock.monotonic() - start, True
            await self.clock.sleep(RESTART_POLL)
        return None, read

    async def _ensure_running(self, spec: StartStop) -> float | None:
        """Send the start and wait for it; send it again while it stays stopped.

        Returns the seconds it took, or None: not running at the deadline, which
        is code 5, the house left changed.
        """
        start = self.clock.monotonic()
        last_sent: float | None = None
        while self.clock.monotonic() - start < RESTART_RUNNING_DEADLINE:
            now = self.clock.monotonic()
            if last_sent is None or now - last_sent >= RESTART_RESEND_AFTER:
                try:
                    await self.port.write(spec.control.address, [spec.start])
                except LOST as err:
                    _LOGGER.warning(
                        "%s capability test: the start write failed: %s",
                        self.table.device,
                        err,
                    )
                last_sent = now
            try:
                sample = await self.table.sample(self.port)
            except LOST:
                sample = None
            if sample is not None and spec.is_running(sample):
                self._run.snapshot["stopped_at"] = None
                return self.clock.monotonic() - start
            await self.clock.sleep(RESTART_POLL)
        self._worst(5)
        self._run.conditions["not_running"] = (
            f"not running {RESTART_RUNNING_DEADLINE:.0f} s after the start"
        )
        return None

    # -- the restore ------------------------------------------------------------

    def _order(self, names: Sequence[str]) -> list[str]:
        controls = self._controls()
        newest_first = list(reversed(names))
        return sorted(
            newest_first,
            key=lambda name: controls[name].restore_rank if name in controls else 0,
        )

    async def _put_back(self, controls: Sequence[Control]) -> None:
        """Restore one check's controls before the next check starts."""
        touched = [c.name for c in controls if c.name in self._run.snapshot["touched"]]
        for name in self._order(touched):
            control = self._controls()[name]
            self._settle(
                await self._restore_one(control, self._run.snapshot["raw"][name])
            )

    def _settle(self, row: RestoreResult) -> None:
        """Keep a restore's result: back, or not back (5).

        A control tried again at the end, after failing in its check, is
        reported once, by its last attempt.
        """
        self._run.restores[:] = [
            kept for kept in self._run.restores if kept.control != row.control
        ]
        self._run.restores.append(row)
        if row.restored:
            self._run.snapshot["touched"].remove(row.control)
        else:
            self._worst(5)

    async def _restore(self) -> None:
        """Put back everything still touched, then make sure a stopped device runs.

        Never budgeted, never deadlined, never skipped; no flush in here, so a
        store that fails cannot cut it short.
        """
        controls = self._controls()
        start_stop = {
            check.start_stop.control.name: check.start_stop
            for check in self.table.checks
            if check.start_stop is not None
        }
        for name in self._order(list(self._run.snapshot["touched"])):
            if name in start_stop:
                continue
            control = controls.get(name)
            if control is None:
                self._worst(5)
                self._run.restores.append(
                    RestoreResult(name, -1, False, 0, "not in this table")
                )
                continue
            try:
                row = await self._restore_one(control, self._run.snapshot["raw"][name])
            except Exception as err:
                # Whatever it is, the controls after this one still go back.
                _LOGGER.exception(
                    "%s capability test: restoring %s failed", self.table.device, name
                )
                row = RestoreResult(
                    name,
                    self._run.snapshot["raw"].get(name, -1),
                    False,
                    0,
                    f"the restore itself failed: {type(err).__name__}: {err}",
                )
            self._settle(row)
        await self._read_again()
        for name, spec in start_stop.items():
            if name not in self._run.snapshot["touched"]:
                continue
            if self._run.snapshot["stopped_at"] is not None:
                await self._ensure_running(spec)
            running = self._run.snapshot["stopped_at"] is None
            self._settle(
                RestoreResult(
                    name,
                    spec.start,
                    running,
                    1,
                    "running" if running else "not seen running",
                )
            )
        # Code 5 is the house as the restore leaves it, decided here and only
        # here: a control that failed in its check and came back since is not
        # a house left changed, and one still out is, whatever came before.
        self._run.codes[:] = [code for code in self._run.codes if code != 5]
        left = any(not row.restored for row in self._run.restores)
        if left or self._run.snapshot["stopped_at"] is not None:
            self._worst(5)

    async def _read_again(self) -> None:
        """Read once more what did not come back, now that the rest is back.

        Putting one control back can put another back with it: an SG resets
        its limitation setting when the switch goes off. A control that now
        holds its snapshot value is restored, whatever its own write said.
        """
        controls = self._controls()
        for row in [r for r in self._run.restores if not r.restored]:
            control = controls.get(row.control)
            if control is None:
                continue
            if await self._held(control) == row.original:
                self._settle(
                    RestoreResult(
                        row.control,
                        row.original,
                        True,
                        row.attempts,
                        "back once the other controls were",
                    )
                )

    async def _restore_one(self, control: Control, original: int) -> RestoreResult:
        """Write the snapshot's value back and check it, trying again on failure.

        Every attempt writes; a write that fails is still followed by a read,
        because a register that already holds the original is restored
        whatever the write said.
        """
        detail = ""
        for attempt in range(1, RESTORE_ATTEMPTS + 1):
            try:
                await self.port.write(control.address, control.encode(original))
            except LOST as err:
                detail = f"{type(err).__name__}: {err}"
                _LOGGER.warning(
                    "%s capability test: restore of %s failed (%s), attempt %s",
                    self.table.device,
                    control.name,
                    detail,
                    attempt,
                )
            held = await self._held(control)
            if held == original:
                return RestoreResult(control.name, original, True, attempt, detail)
            detail = detail or f"read {held}, wanted {original}"
            await self.clock.sleep(RESTORE_PAUSE)
        return RestoreResult(control.name, original, False, RESTORE_ATTEMPTS, detail)


# -- what tables share ---------------------------------------------------------


def switch(control: Control, on: bool) -> Write:
    """Return the write that sets a switch on or off, in the device's own encoding."""

    def choose(snapshot: Mapping[str, int], _sample: Sample) -> int | None:
        pair = control.encoding_of(snapshot[control.name])
        if pair is None:
            return None
        return pair[0] if on else pair[1]

    return Write(control, choose)


def followed(
    reading: str,
    expected: Callable[[Mapping[str, int]], float],
    tolerance: float,
) -> Effect:
    """Return an effect: `reading` settles within `tolerance` of what was written.

    The last third of the samples after the write is judged, so a ramp is not
    held against the device. A reading missing from them is INCONCLUSIVE.
    """

    def judge(
        before: Sequence[Sample], after: Sequence[Sample], written: Mapping[str, int]
    ) -> Verdict:
        tail = after[-max(1, len(after) // 3) :]
        values = [s.get(reading) for s in tail]
        if not values or any(not isinstance(v, int | float) for v in values):
            return Verdict(INCONCLUSIVE, f"{reading} did not read")
        want = expected(written)
        worst = max(abs(float(v) - want) for v in values)  # type: ignore[arg-type]
        start = before[0].get(reading) if before else None
        detail = f"{reading} went from {start} to {values[-1]}, wanted {want:g}"
        if worst <= tolerance:
            return Verdict(CONFIRMED, detail)
        return Verdict(NO_EFFECT if start is not None else INCONCLUSIVE, detail)

    return judge


__all__ = [
    "CONFIRMED",
    "DROPPED",
    "INCONCLUSIVE",
    "MATCH",
    "NO_EFFECT",
    "OFF_BY",
    "REFUSED",
    "SKIPPED",
    "Check",
    "Control",
    "DocumentedCapabilityTest",
    "Effect",
    "Guard",
    "Options",
    "Outcome",
    "Port",
    "RestoreResult",
    "Sample",
    "StartStop",
    "Step",
    "Table",
    "Verdict",
    "Write",
    "followed",
    "switch",
]
