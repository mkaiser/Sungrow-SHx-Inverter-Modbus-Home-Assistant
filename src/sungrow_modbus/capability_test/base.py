"""The run's state, its progress and budget, and its reads and writes."""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Mapping
import logging
import math
import time
from typing import Any

from modbus_connection import ModbusError, ModbusExceptionError, ServerDeviceBusyError
from modbus_connection.model import RegisterField

from ..addresses import DIRECT_ONLY_PROBE
from ..hybrid_inverter import export_scale
from ..hybrid_inverter.capabilities import Capability
from ..hybrid_inverter.device import PV_POWER, SungrowInverter
from ..model import SETTLES_NOTHING
from .probes import NEVER_SNAPSHOTTED, Probe
from .records import (
    SAMPLE_COMPONENTS,
    Clock,
    Options,
    Progress,
    RealClock,
    RestoreResult,
    Sample,
    Snapshot,
)
from .thresholds import (
    CEILING_RECOVERY,
    CLOCK_BUDGET,
    EFFECT_BUDGET,
    EMS_HEARTBEAT_BUDGET,
    IMPORT_LIMIT_BUDGET,
    PREFLIGHT_BUDGET,
    PV_CUT_BUDGET,
    READBACK_BUDGET,
    SNAPSHOT_PAUSE,
    STOP_POLL,
    WAIT_TICK,
    WINDOW_BUDGET,
)
from .verdicts import DROPPED, NO_SNAPSHOT, REFUSED, SCALE_UNKNOWN, SEVERITY

_LOGGER = logging.getLogger(__name__)


def refused(err: BaseException) -> bool:
    """Whether a failed write is the device refusing it.

    Only an exception response is: a lost connection, a timeout or a busy
    answer (0x06, ask me later) says nothing about the register, and a
    refusal is recorded as established where a drop is not.
    """
    return isinstance(err, ModbusExceptionError) and not isinstance(
        err, ServerDeviceBusyError
    )


class SnapshotNotSaved(Exception):
    """The caller's snapshot store failed; the link had nothing to do with it.

    Raised from whatever the store raised, and told apart by where it came
    from, not by its type: a full disk raises `OSError`, and so do a lost
    connection and a timeout, which the engine reports as a lost link. Not an
    `OSError` itself, so no check's `except OSError` around a write takes it
    for a dropped write and goes on writing without a snapshot.

    The message carries no path: it goes into the published block, and a path
    can name the person whose home directory it is in. The log has it
    (`__cause__`).
    """


def _said(err: Exception) -> str:
    """Return an error's type and text, an `OSError`'s without its file names."""
    if isinstance(err, OSError) and err.strerror:
        return f"{type(err).__name__}: {err.strerror}"
    return f"{type(err).__name__}: {err}"


def _reporting(
    store: Callable[[Snapshot], Awaitable[None]],
) -> Callable[[Snapshot], Awaitable[None]]:
    """Wrap the caller's store so that its failure raises `SnapshotNotSaved`."""

    async def save(snapshot: Snapshot) -> None:
        try:
            await store(snapshot)
        except Exception as err:  # the caller's store, whatever it raises
            raise SnapshotNotSaved(_said(err)) from err

    return save


class CapabilityTestBase:
    """What every phase of a run shares: its state, clock, reads and writes."""

    def __init__(
        self,
        inverter: SungrowInverter,
        *,
        options: Options | None = None,
        on_progress: Progress | None = None,
        clock: Clock | None = None,
        on_snapshot: Callable[[Snapshot], Awaitable[None]] | None = None,
        on_wait: Callable[[], None] | None = None,
        sungrow_pack: bool = False,
        members_battery: Callable[[], Mapping[str, float | None]] | None = None,
    ) -> None:
        """Prepare a run. Nothing is read and nothing is written until `async_run`.

        `members_battery` returns the other cluster members' battery power, in
        W by a member's label, as their own entries last read it: no read of
        this run's. Each bracketed check records it beside its windows
        (`EffectResult.members`) and judges nothing by it. Two MG6RLs on one
        battery move it through the slave when the master is commanded (#786),
        and only these readings can show that.

        `sungrow_pack` says a Sungrow pack answered on its own unit, which the
        inverter alone cannot see; with an SBR's capacity it grants
        `Capability.SUNGROW_BATTERY`, as the integration's setup does.

        `on_wait` is called every `WAIT_TICK` seconds while the run waits for
        the inverter to stop, start or generate -- a heartbeat, carrying no
        progress, for a waiting time measured in minutes.
        """
        self.inverter = inverter
        self.options = options or Options()
        self.clock = clock or RealClock()
        self.wall_time: Callable[[], float] = time.time
        """This machine's time (epoch), what the inverter's clock is compared with."""
        self._progress = on_progress
        self._on_wait = on_wait
        self._last_tick = 0.0
        #: Every save goes through this, so the store's failure reaches the
        #: engine as `SnapshotNotSaved` wherever it happened.
        self._on_snapshot = None if on_snapshot is None else _reporting(on_snapshot)
        self._sungrow_pack = sungrow_pack
        self._members_battery = members_battery
        #: The members' readings during the window under way, by label.
        self._member_samples: dict[str, list[float]] | None = None
        self.snapshot = Snapshot(taken_at=0.0)
        self.capabilities: frozenset[Capability] = frozenset()
        self.plan: tuple[Probe, ...] = ()
        self.conditions: dict[str, Any] = {}
        self.direct: bool | None = True
        """Whether this endpoint is the inverter's own port rather than a
        dongle, or `None` where the link would not say. Decides whether the
        readback legs can be believed: a WiNet-S forwards a write and then
        answers the old value when it is read back, so through one "write it
        and read it back" settles nothing. `None` is not `False` -- it means
        the question could not be put, and the report says so rather than
        discarding legs A and B on a guess."""
        self._transport_checked = False
        """Whether `direct` was measured. A restore run on its own -- the CLI's
        `--restore`, Home Assistant's repair -- has had no preflight, and must
        not take the default for a cable."""
        self.unestablished: list[str] = []
        self._last_refused: str | None = None
        self._word_error: str | None = None
        """The exception the last failed `_write_word` came back with."""
        self.unrestorable: dict[str, str] = {}
        """Field name to why it is never written: its own value would not go
        back (`verdicts.UNRESTORABLE`). No check writes these, whoever asks
        (`_withheld`)."""
        #: True while `async_restore` runs: a failed snapshot save is then
        #: logged, not raised (`_touch`).
        self._restoring = False
        #: What the last restore found, kept on the run: a run cancelled after
        #: its restore still leaves the driver what went back.
        self.last_restores: list[RestoreResult] | None = None
        self.refusals: dict[str, str] = {}
        """Field name to the exception a write came back with, verbatim.

        Kept because "refused" is not a finding on its own: the device saying a
        value is out of range and the device saying it is busy are different
        facts, and only one of them is about the register.
        """
        self._taken: list[float] = []
        """Every value this run has written anywhere, so no two controls get the
        same one. Held on the run rather than in the readback walk, because the
        behavioural phase picks a value too -- and a forced charge at the value
        the charge limit already holds is exactly the collision that makes a
        write to the wrong address invisible."""
        self.export_write_scale: int | None = None
        """How this firmware writes 13074: what `export_scale`'s probe answered,
        else the factor measured on this exact firmware, else `None`. No check
        writes 13074 while it is `None` (`_export_limit_unsafe`)."""
        self._export_mode_read: int | None = None
        """What 13087 held when the scale probe declined, or None."""
        self.accepted_forced_w: float | None = None
        """What the pack actually took for the last forced command.

        Not the same as what was asked for: a BMS clamps to its own live limit,
        which moves with charge and temperature. The effect checks compare
        measured power against what was *accepted*, because comparing against a
        figure the device already declined would report the clamp as a finding.
        """
        self._deadlines: dict[str, float] = {}
        self._stopped = False
        self._done = 0
        self._total = 1
        self._codes: set[int] = {0}
        #: Components whose last refresh went unanswered (`_refresh`, `_now`).
        self._unanswered: set[str] = set()

    # -- progress and budget -------------------------------------------------

    def _step(self, label: str) -> None:
        """Advance the progress bar by one counted unit."""
        self._done += 1
        if self._progress is not None:
            self._progress(min(self._done / self._total, 1.0), label)

    def _tick(self, *, start: bool = False) -> None:
        """Call `on_wait` once per `WAIT_TICK` of a wait; `start` begins one."""
        now = self.clock.monotonic()
        if start:
            self._last_tick = now
        elif now - self._last_tick >= WAIT_TICK:
            self._last_tick = now
            if self._on_wait is not None:
                self._on_wait()

    def _plan_budget(self) -> None:
        """Fix every phase deadline now, against one origin.

        Absolute rather than cumulative, and that is the point: a preflight that
        overruns spends its own slack and leaves the readback's deadline exactly
        where it was. Cumulative budgets let the first slow phase eat the phase
        that would have found something.
        """
        start = self.clock.monotonic()
        running = start
        effect = EFFECT_BUDGET + CEILING_RECOVERY
        effect += PV_CUT_BUDGET if self.options.cut_pv else 0.0
        effect += WINDOW_BUDGET * (
            self.options.charge_window + self.options.discharge_window
        )
        effect += IMPORT_LIMIT_BUDGET if self.options.import_limit else 0.0
        effect += EMS_HEARTBEAT_BUDGET if self.options.ems_heartbeat else 0.0
        effect += CLOCK_BUDGET if self.options.clock else 0.0
        for name, budget in (
            ("preflight", PREFLIGHT_BUDGET),
            ("readback", READBACK_BUDGET),
            ("effect", effect),
        ):
            running += budget
            self._deadlines[name] = running

    def request_stop(self) -> None:
        """Ask the run to end at its next check, then put everything back.

        Every phase counts as out of time from here on, so each check left
        is recorded rather than run, and no restart is started. The check
        under way ends its watch (`_wait`, `_window`) and puts its controls
        back. The restore never consults a deadline, so it runs in full as
        always.
        """
        self._stopped = True

    async def _wait(self, seconds: float) -> None:
        """Wait inside a check, or until the run is asked to stop.

        Home Assistant's stop leaves a run 20 s to put everything back, and a
        forced charge alone is watched for longer: waited out in full, the link
        closed on a house still charging
        (`.wiki/raw/mkaiser-ha-stop-mid-run-2027-01-01.md`). A wait cut short is
        no measurement: `_window` reads nothing once the run is stopped.
        Never used by the restore.
        """
        while seconds > 0 and not self._stopped:
            step = min(seconds, STOP_POLL)
            await self.clock.sleep(step)
            seconds -= step

    @property
    def stopped(self) -> bool:
        """Whether somebody asked this run to end early."""
        return self._stopped

    def _expired(self, phase: str) -> bool:
        """Whether this phase is out of time, or the run was asked to stop.

        Never consulted by the restore.
        """
        if self._stopped:
            return True
        return self.clock.monotonic() >= self._deadlines.get(phase, math.inf)

    def _skips(self, name: str) -> bool:
        """Whether `Options.skip` or `Options.futile` leaves this check out.

        Recorded in `skipped_established` or `skipped_futile`, by which.
        """
        if name in self.options.skip:
            key = "skipped_established"
        elif name in self.options.futile:
            key = "skipped_futile"
        else:
            return False
        skipped = self.conditions.setdefault(key, [])
        if name not in skipped:
            skipped.append(name)
        return True

    def _note(self, sentence: str) -> None:
        """Record something this run could not establish."""
        if sentence not in self.unestablished:
            self.unestablished.append(sentence)

    def _worst(self, code: int) -> None:
        """Remember a code, so the run ends in the most serious one seen."""
        self._codes.add(code)

    @property
    def code(self) -> int:
        """The most serious outcome this run reached."""
        return max(self._codes, key=SEVERITY.index)

    # -- reading -------------------------------------------------------------

    async def _refresh(self, *names: str) -> bool:
        """Re-read some components, tolerating a component that will not answer.

        Tolerated rather than raised: a poll losing one block is normal on this
        hardware, and a run that aborts on the first missing optional component
        would never complete on an inverter without a battery. Returns whether
        every one answered: one that did not keeps its last values, which are
        no reading of now, and `_now` gives none of them.
        """
        answered = True
        for name in names:
            try:
                await self.inverter.component(name).async_update()
            except (ModbusError, TimeoutError, OSError) as err:
                _LOGGER.debug("capability test: %s did not answer: %s", name, err)
                self._unanswered.add(name)
                answered = False
            else:
                self._unanswered.discard(name)
        return answered

    def _value(self, name: str) -> Any:
        """Return a decoded field, or None where the device has no such field."""
        try:
            return self.inverter.field(name)
        except AttributeError:
            return None

    def _shown(self, name: str) -> Any:
        """Return `_value(name)`, or its stand-in where the register does not report."""
        try:
            return self.inverter.shown(name)
        except AttributeError:
            return None

    def _now(self, name: str) -> Any:
        """Return a field as its component's last refresh read it, or None.

        None where that refresh went unanswered: the component then still
        holds the poll before, and a check that counted it would measure the
        house of a moment ago -- a "during" window that repeats "before", a
        charge still "held" because nothing said otherwise. `_value` gives
        the last value read whatever its age, for a report that says so.
        """
        for component in self._unanswered:
            if name in self.inverter.component(component).resolved_fields:
                return None
        return self._value(name)

    def _pv_now(self) -> Any:
        """Return the PV power as the last refresh read it, or None.

        `shown`, not the register: firmware P023 reads 0 W at 5017 below
        about 100 W of PV, and a guard that took that for darkness would be
        wrong about the house (`Derived.pv_power`).
        """
        if self._now(PV_POWER) is None:
            return None
        return self._shown(PV_POWER)

    async def _raw(self, probe: Probe) -> int | None:
        """Read the register's own word, which is leg B's whole evidence.

        Deliberately not routed through the component: the component would
        decode it with the very factor under test, and a value that has been
        through that factor cannot be used to check it.
        """
        component = self.inverter.component(probe.component)
        resolved = component.resolved_fields.get(probe.field)
        if resolved is None:
            return None
        if resolved.count != 1:
            # Every control in `PROBES` is one U16, which a test asserts. A
            # wider one would need its word order applied here, and applying
            # the map's word order would put the map back into leg B.
            return None
        try:
            words = await self.inverter.async_read_words("holding", resolved.address, 1)
        except (ModbusError, TimeoutError, OSError) as err:
            _LOGGER.debug(
                "capability test: raw read of %s failed: %s", probe.field, err
            )
            return None
        return words[0]

    async def _sample(self) -> Sample:
        """Read one moment of the house; what did not answer is None in it."""
        await self._refresh(*SAMPLE_COMPONENTS)
        return Sample(
            at=self.clock.monotonic(),
            pv=self._pv_now(),
            battery=self._now("battery_power"),
            export=self._now("export_power_raw"),
            load=self._now("load_power"),
            soc=self._now("battery_level"),
        )

    async def _one_sample(self) -> Sample:
        """Read one moment a decision is made on alone, asking again if lost.

        A window forgives a lost sample by having others. A check decided on
        one sample -- is there PV to cut, is the battery charging -- has
        nothing else, and on a link something else polls one read can drop
        while the next answers: three attempts, as `_snapshot_read` has.
        """
        sample = await self._sample()
        for _ in range(2):
            if not self._unanswered.intersection(SAMPLE_COMPONENTS):
                break
            await self.clock.sleep(SNAPSHOT_PAUSE)
            sample = await self._sample()
        return sample

    # -- writing -------------------------------------------------------------

    WRITE_SETTLE = 1.5
    """Seconds between a write and the read that checks it. The YAML package
    used one second for its switch verification and a tenth for its selects,
    and both worked; this is the larger of the two with room for a dongle."""

    #: What tells a cable from a dongle: see `addresses.DIRECT_ONLY_PROBE`.
    #: `document_probes.PROBES` reads the same register for the diagnosis.
    DIRECT_ONLY = DIRECT_ONLY_PROBE

    #: Three attempts, a second apart, for the same reason `SNAPSHOT_PAUSE`
    #: has them: on a link somebody else is polling, one read can simply miss.
    TRANSPORT_ATTEMPTS = 3
    TRANSPORT_PAUSE = 1.0

    async def _detect_transport(self) -> bool | None:
        """Whether this endpoint is the inverter's own port rather than a dongle.

        Worth its own read, because it decides what the run may claim. A WiNet-S
        forwards a write and then answers a **stale** value when the register is
        read back -- measured at gerd, where cable and dongle disagreed about
        33047 before anything was written, and a write sent over the dongle
        arrived while the dongle went on reporting the old figure.

        So through a dongle, "write it and read it back" is not evidence: it
        cannot tell a dropped write from a cache, in either direction. Leg C is
        untouched, since watching real power change needs no readback at all.

        **And waiting does not fix it**, which is the measurement that decides
        this rather than a guess. Polled every 5 s for two minutes, the same
        dongle never once reported a value the cable had confirmed -- and the
        figure it kept returning was hours old, not seconds. So there is no
        settling time the tool could sit out to earn legs A and B back on a
        dongle, and offering one would only make a stale answer look ripe.

        **Three answers, not two**, and the third is the point. Treating *any*
        failure as a dongle is wrong in the one direction that costs
        something: a lost read is not a refusal. On a cable with Home Assistant
        polling alongside, a lost read would stamp the readback table "not
        evidence" while the diagnosis half of the same document said "direct to
        the inverter's LAN port" -- and over a VPN, where 10-second timeouts
        are measured, that would be the common case rather than the unlucky
        one.

        So a *refusal* -- the device answering with an exception code -- is
        evidence and means a dongle, while a connection lost, a timeout or a
        desync is the link failing to carry the question and is evidence of
        nothing. `model.SETTLES_NOTHING` sits with the latter: it means ask
        me later, not there is no such register. Undetermined returns `None`,
        which the report renders as an unknown rather than as a dongle,
        because asserting a dongle discards legs A and B.
        """
        for attempt in range(self.TRANSPORT_ATTEMPTS):
            try:
                await self.inverter.async_read(self.DIRECT_ONLY)
            except SETTLES_NOTHING:
                pass
            except ModbusExceptionError:
                return False
            except (ModbusError, TimeoutError, OSError):
                pass
            else:
                return True
            if attempt < self.TRANSPORT_ATTEMPTS - 1:
                await self.clock.sleep(self.TRANSPORT_PAUSE)
        return None

    async def _touch(self, field: str, word: int | None = None) -> None:
        """Record that this run is about to write `word` to `field`, and flush it first.

        Before the write, for the snapshot's reason: a write that lands and a
        process that dies before saying so would leave a register changed that
        the snapshot does not know was touched. See `Snapshot.touched`.

        `word` is the raw word about to go out, where it is known. Anything
        but the snapshot's own word -- an unknown one included, and any word
        to 13074, whose firmware may multiply it -- marks the field as moved
        (`Snapshot.moved`).
        """
        added: list[list[str]] = []
        touched = self.snapshot.touched
        if touched is not None and field not in touched:
            touched.append(field)
            added.append(touched)
        moved = self.snapshot.moved
        if (
            moved is not None
            and field not in moved
            and (
                word is None
                or field == "export_power_limit"
                or word != self.snapshot.raw.get(field)
            )
        ):
            moved.append(field)
            added.append(moved)
        if added and self._on_snapshot is not None:
            try:
                await self._on_snapshot(self.snapshot)
            except Exception:
                if not self._restoring:
                    # The write is not sent, so there is nothing to put back.
                    for names in added:
                        names.remove(field)
                    raise
                # In the restore, the write it precedes puts a word back: a
                # store that fails must not leave the fields after it changed.
                # Before the restore it still stops the write.
                _LOGGER.exception(
                    "capability test: the snapshot could not be saved during the "
                    "restore; putting back the rest anyway"
                )

    def _word_for(self, probe: Probe, value: float) -> int | None:
        """Return the one word a component write of `value` sends, or None.

        None wherever the library does more than encode: a validator that
        rewrites the value, a scale read from the device, or more than one
        register.
        """
        resolved = self.inverter.component(probe.component).resolved_fields.get(
            probe.field
        )
        if (
            resolved is None
            or not isinstance(resolved.field, RegisterField)
            or resolved.count != 1
            or resolved.scale_address is not None
            or resolved.field.writable is not True
        ):
            return None
        try:
            words = resolved.field.encode(value)
        except (ValueError, TypeError, NotImplementedError):
            return None
        return words[0] if len(words) == 1 else None

    def _withheld(self, probe: Probe) -> str | None:
        """Say why a check may not write `probe`, or None where it may.

        Never write what cannot be put back: a control with no word in the
        snapshot would be left changed, and no row of the restore would say so.
        The restore itself is never held off; it writes the owner's values.
        """
        if self._restoring or probe.field in NEVER_SNAPSHOTTED:
            return None
        if probe.field in self.unrestorable:
            return REFUSED
        if probe.field not in self.snapshot.values:
            return NO_SNAPSHOT
        return None

    async def _write(self, probe: Probe, value: float) -> str | None:
        """Write one control. Returns a verdict word on failure, None on success.

        The refusal is recorded with **which exception came back**, in
        `self.refusals`, because "refused" on its own is not a finding. An
        exception 0x04 is the device saying the value is out of range, which is
        a fact about the register; 0x06 is the device saying it is busy, which
        on a link something else is polling is a fact about the afternoon. A
        refusal without its exception type cannot be explained afterwards, nor
        told apart from one that fails to reproduce.
        """
        if self.options.dry_run:
            return None
        if (withheld := self._withheld(probe)) is not None:
            return withheld
        await self._touch(
            probe.field,
            round(value / probe.spec_units_per_count)
            if probe.raw_only
            else self._word_for(probe, value),
        )
        if probe.raw_only:
            # A value, like every other write: the register's own counts are
            # `spec_units_per_count`, which is 1 for the discharge windows and
            # 0.01 kW for the import limit. A restore's fallback writes the
            # snapshot's value through here, so a value taken as a word would
            # put 20.00 kW back as 0.20.
            word = round(value / probe.spec_units_per_count)
            failure = await self._write_word(probe, word)
            if failure is not None:
                # Which register, and what came back: a dropped link names
                # neither on its own, and a check writing sixteen words is
                # undiagnosable without both.
                because = f" ({self._word_error})" if self._word_error else ""
                self.refusals[probe.field] = (
                    f"the raw write of {probe.field} (register "
                    f"{probe.spec_register}) {failure}{because}"
                )
                self._last_refused = probe.field
                return failure
            return None
        factor = self.export_write_scale
        if probe.field == "export_power_limit" and factor is None:
            # Every caller asks `_export_limit_unsafe` first, and the restore
            # has words of its own (`_write_back`): a limit is never guessed.
            self.refusals[probe.field] = SCALE_UNKNOWN
            self._last_refused = probe.field
            return DROPPED
        try:
            if probe.field == "export_power_limit" and factor is not None:
                await self.inverter.async_write_word(
                    export_scale.LIMIT.address, export_scale.word_for(value, factor)
                )
            else:
                await self.inverter.component(probe.component).write(probe.field, value)
        except (ModbusError, TimeoutError, OSError) as err:
            self.refusals[probe.field] = f"{type(err).__name__}: {err}"
            self._last_refused = probe.field
            if refused(err):
                _LOGGER.debug(
                    "capability test: %s refused %s: %s", probe.field, value, err
                )
                return REFUSED
            _LOGGER.debug(
                "capability test: %s dropped on %s: %s", probe.field, value, err
            )
            return DROPPED
        return None

    async def _write_word(self, probe: Probe, word: int) -> str | None:
        """Write one raw word to a control's register. None on success.

        Refusals are deliberately **not** recorded in `self.refusals`: on a
        multiplying firmware this write is expected to be refused, and that
        table is what the report quotes for the probe's own write.
        """
        if self.options.dry_run:
            return None
        if (withheld := self._withheld(probe)) is not None:
            return withheld
        await self._touch(probe.field, word)
        component = self.inverter.component(probe.component)
        resolved = component.resolved_fields.get(probe.field)
        self._word_error = None
        if resolved is None or resolved.count != 1:
            return REFUSED
        try:
            await self.inverter.async_write_word(resolved.address, word)
        except (ModbusError, TimeoutError, OSError) as err:
            self._word_error = f"{type(err).__name__}: {err}"
            if refused(err):
                _LOGGER.debug(
                    "capability test: %s refused word %s: %s", probe.field, word, err
                )
                return REFUSED
            _LOGGER.debug(
                "capability test: %s dropped word %s: %s", probe.field, word, err
            )
            return DROPPED
        return None
