"""Putting everything back, and restarting an inverter the run stopped.

The restore is never budgeted, never deadlined and never skipped.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Iterable
import logging
import math

from modbus_connection import ModbusError

from ..dump import BLOCK, DUMP_BANDS
from ..hybrid_inverter import export_scale
from ..hybrid_inverter.derived import RUNNING_STATES
from ..hybrid_inverter.device import PV_POWER
from ..model import SETTLES_NOTHING
from .base import refused
from .clock_steps import CLOCK_OFFSET, ClockSteps
from .probes import (
    CHARGE_ENABLE,
    EMS_MODE,
    ENUMERATIONS,
    EXPORT_MODE,
    FEED_IN_RATIO,
    FORCED_CMD,
    PROBES,
    PV_CUT,
    RESTORE_EQUIVALENT,
    START_WORD_PROBE,
    Probe,
)
from .records import RestartResult, RestoreResult, Snapshot
from .states import (
    RUNNING_STATES_STOPPED,
    START_WORD,
    STOP_WORD,
    is_running,
    is_standby,
    is_starting,
)
from .thresholds import (
    RESTART_DWELL,
    RESTART_GENERATING_DEADLINE,
    RESTART_POLL,
    RESTART_RESEND_AFTER,
    RESTART_RUNNING_DEADLINE,
    RESTART_STOP_DEADLINE,
    RESTORE_ATTEMPTS,
    RESTORE_PAUSE,
    SNAPSHOT_PAUSE,
)
from .verdicts import CONFIRMED, DROPPED, INCONCLUSIVE, REFUSED, SKIPPED

_LOGGER = logging.getLogger(__name__)

#: What the restore walks, and in this order. The order things are written,
#: with one rule that outranks it: the forced-charge command
#: goes back to Stop **first**, before anything else, because it is the only
#: register in the set that makes the inverter do something rather than merely
#: describe a limit. Putting a power back while the inverter is still forcing a
#: charge at the old one is a worse intermediate state than any other. PV cut
#: comes straight after: it acts too, but by stopping, which costs only energy.
#: The forced-charging enable goes back with them, before its window, so a
#: half-restored schedule is one that is off.
RESTORE_FIRST = (FORCED_CMD.field, EMS_MODE.field, PV_CUT.field, CHARGE_ENABLE.field)
#: What goes back after the export power limit (13074): feed-in limitation
#: (13087), because on B001 firmware 13074 ignores every write while 13087 is
#: off -- no exception, no change. A run that lifted the mode to probe the limit
#: has to put the limit back while the mode is still on, or the limit's restore
#: lands nowhere and the house keeps the probe's value. Placed after every other
#: field `restore_order` orders; the state-of-charge pair the restore appends
#: after it touches neither register.
RESTORE_AFTER_EXPORT_LIMIT = (EXPORT_MODE.field,)
#: What goes back before the export power limit: the feed-in ratio (13088),
#: which may move 13074 with it. Put back first, 13074 after it at its measured
#: factor, and feed-in limitation last, so neither write lands while it is off.
RESTORE_BEFORE_EXPORT_LIMIT = (FEED_IN_RATIO.field,)


def restore_order(fields: Iterable[str]) -> tuple[str, ...]:
    """Return the fields to restore, `RESTORE_FIRST` first.

    `RESTORE_BEFORE_EXPORT_LIMIT` comes straight after them, and
    `RESTORE_AFTER_EXPORT_LIMIT` after every other field, which puts the
    export power limit between the two.

    The state-of-charge pair is not ordered here: which half moves first
    depends on the values, so the restore puts it after these in the order
    `soc_pair_order` computes.
    """
    remaining = list(fields)
    first = [name for name in RESTORE_FIRST if name in remaining]
    early = [name for name in RESTORE_BEFORE_EXPORT_LIMIT if name in remaining]
    last = [name for name in RESTORE_AFTER_EXPORT_LIMIT if name in remaining]
    middle = [name for name in remaining if name not in (*first, *early, *last)]
    return (*first, *early, *middle, *last)


def soc_pair_order(
    current_min: float | None,
    current_max: float | None,
    target_min: float | None,
    target_max: float | None,
) -> tuple[str, ...]:
    """Return the two state-of-charge fields in an order that never crosses.

    Moving the minimum up past a maximum that has not moved yet is refused, and
    so is moving the maximum down past a minimum that has not moved yet. Raising
    the ceiling first, or lowering the floor first, is always safe.
    """
    low, high = "battery_min_soc", "battery_max_soc"
    if None in (current_min, current_max, target_min, target_max):
        return (low, high)
    if target_min > current_min:  # type: ignore[operator]
        return (high, low)
    return (low, high)


class RestoreSteps(ClockSteps):
    """Restore the snapshot, and make sure the inverter is left running."""

    #: The running state the wait for a start read last, None where it was lost.
    _last_state: int | None = None

    # -- restore: the part that is never budgeted ----------------------------

    def _probe_for(self, name: str) -> Probe | None:
        """Find a probe row by field name, enumerations included."""
        for probe in (*PROBES, *ENUMERATIONS):
            if probe.field == name:
                return probe
        return None

    async def async_restore(
        self, snapshot: Snapshot | None = None
    ) -> list[RestoreResult]:
        """Put every control back, and prove it went back.

        No deadline is consulted anywhere in here, and that is deliberate to the
        point of being the module's first rule. Every early exit -- an expired
        budget, a guard, a cancellation, an exception -- arrives here, and a
        restore that could be cut short by a clock would turn a run that ran out
        of time into a house left changed.

        A field that will not go back does not stop the others. A link can be
        lost *during* a restore; the answer is not to try harder on that field
        but to make sure its failure cannot take the rest with it.

        **Only what this run touched** (`Snapshot.touched`). Over a cable, a
        register that differs without a write of this run was changed by
        someone else meanwhile, an automation or the app: it is left as it is
        and named (`_untouched`). Through a dongle the snapshot is the dongle's
        cache, and writing the cached word into such a register could only put
        an older figure in place of the real one. A restore with no preflight
        behind it measures the transport first, because it may be running
        through a dongle that the snapshot's run was not. **Through a dongle,
        nor what it sent only its own word** (`Snapshot.moved`): a refusal there
        proves nothing, but a register given back what it held is unchanged
        either way.
        """
        self._restoring = True
        try:
            return await self._async_restore(snapshot or self.snapshot)
        finally:
            self._restoring = False

    async def _async_restore(self, snapshot: Snapshot) -> list[RestoreResult]:
        """Restore `snapshot`; `async_restore` says how."""
        if not self._transport_checked:
            self.direct = await self._detect_transport()
            self._transport_checked = True
        names = [name for name in snapshot.values if self._probe_for(name) is not None]
        order = list(restore_order(names))
        if "battery_min_soc" in order and "battery_max_soc" in order:
            pair = soc_pair_order(
                self._value("battery_min_soc"),
                self._value("battery_max_soc"),
                snapshot.values.get("battery_min_soc"),
                snapshot.values.get("battery_max_soc"),
            )
            order = [name for name in order if name not in pair]
            order.extend(pair)

        if self.export_write_scale is None:
            self.export_write_scale = snapshot.export_write_scale
        results: list[RestoreResult] = []
        for name in snapshot.values:
            if name == CLOCK_OFFSET or self._probe_for(name) is not None:
                continue
            # A leftover saved under a name this version no longer has: there
            # is no register to write it to, and that is not a restore.
            if snapshot.touched is not None and name not in snapshot.touched:
                self._note(f"{name} is in the snapshot and unknown here; never written")
                continue
            results.append(
                RestoreResult(
                    field=name,
                    original=snapshot.values[name],
                    readback=None,
                    restored=False,
                    attempts=0,
                    detail="unknown to this version: no register to write it back to",
                )
            )
        if CLOCK_OFFSET in snapshot.values:
            order.append(CLOCK_OFFSET)
        for name in order:
            try:
                result = (
                    await self._restore_clock(snapshot)
                    if name == CLOCK_OFFSET
                    else await self._restore_field(snapshot, name)
                )
            except Exception as err:
                # Whatever it is, the fields after this one still go back.
                _LOGGER.exception("capability test: restoring %s failed", name)
                result = RestoreResult(
                    field=name,
                    original=snapshot.values.get(name),
                    readback=None,
                    restored=False,
                    attempts=0,
                    detail=f"the restore itself failed: {type(err).__name__}: {err}",
                )
            if result is not None:
                results.append(result)
        if any(not row.restored for row in results):
            self._worst(5)
        self.last_restores = results
        return results

    async def _restore_field(
        self, snapshot: Snapshot, name: str
    ) -> RestoreResult | None:
        """Put one field of `snapshot` back where it may have changed."""
        probe = self._probe_for(name)
        original = snapshot.values.get(name)
        if probe is None or original is None:
            return None
        word = snapshot.raw.get(name)
        if snapshot.touched is not None and name not in snapshot.touched:
            if self.direct is True:
                return await self._untouched(probe, original, word)
            return RestoreResult(
                field=name,
                original=float(original),
                readback=self._value(name),
                restored=True,
                attempts=0,
                detail=(
                    "never written by this run, so left alone: through "
                    "a WiNet-S the snapshot is the dongle's cache"
                ),
            )
        if (
            self.direct is not True
            and snapshot.moved is not None
            and name not in snapshot.moved
        ):
            # Touched, but only ever sent the word the snapshot found, so
            # nothing this run wrote can have moved it, landed or not. A
            # cable reads first and needs no such argument.
            return RestoreResult(
                field=name,
                original=float(original),
                readback=self._value(name),
                restored=True,
                attempts=0,
                detail=(
                    "this run sent it only its own word"
                    + ("" if word is None else f" {word}")
                    + ", which cannot have changed it, so left alone"
                ),
            )
        equivalent = (
            None if word is None else RESTORE_EQUIVALENT.get(name, {}).get(word)
        )
        if equivalent is not None:
            await self._refresh(probe.component)
            if self.direct is True and await self._holds(probe, float(original), word):
                # Never changed, so nothing to put back: writing the
                # equivalent would be a write this run did not need.
                return RestoreResult(
                    field=name,
                    original=float(original),
                    readback=self._value(name),
                    restored=True,
                    attempts=0,
                    detail="already holding its original value",
                )
            # The register refuses the word the snapshot found; put back
            # the one that behaves the same, and say so in the row.
            result = await self._restore_one(probe, float(equivalent), equivalent)
            return result._replace(
                original=float(original),
                detail=(
                    f"the snapshot's word 0x{word:04X} is refused by the "
                    f"register, so 0x{equivalent:04X}, which behaves the "
                    "same, was put back"
                    + (f"; {result.detail}" if result.detail else "")
                ),
            )
        return await self._restore_one(
            probe, float(original), word, by_block=name in snapshot.from_block
        )

    async def _untouched(
        self, probe: Probe, original: float | int, word: int | None
    ) -> RestoreResult:
        """Read a field this run never wrote, over a cable, and leave it alone.

        One that no longer holds the snapshot's word is named in the report:
        the registers do not say who changed it, and an inverter could have,
        as a side effect of another write, though none is known to.
        """
        row = RestoreResult(
            field=probe.field,
            original=float(original),
            readback=None,
            restored=True,
            attempts=0,
            detail="never written by this run, and it could not be read afterwards",
        )
        for attempt in range(RESTORE_ATTEMPTS):
            if attempt:
                await self.clock.sleep(RESTORE_PAUSE)
            answered = await self._refresh(probe.component)
            now = self._value(probe.field) if answered else None
            if now is None:
                continue
            if await self._holds(probe, float(original), word):
                return row._replace(
                    readback=now, detail="already holding its original value"
                )
            if word is not None:
                # `_holds` reads the word on its own: a lost read there is no
                # difference, so the word has to be seen to differ.
                read = await self._raw(probe)
                if read is None or read == word:
                    continue
            detail = (
                f"changed from {float(original):g} to {float(now):g} during the "
                "test, but not by a write of the test; left as it is"
            )
            self._note(f"{probe.field} {detail}")
            return row._replace(readback=now, detail=detail, changed_elsewhere=True)
        return row

    async def _restore_one(
        self,
        probe: Probe,
        original: float,
        word: int | None = None,
        *,
        by_block: bool = False,
    ) -> RestoreResult:
        """Put one control back, and prove it: read first, write only if needed.

        Reading first is not an optimisation. An inverter can silently ignore
        the write of a probe value, leaving nothing to undo, and then refuse
        the write of the original -- so a restore judged by its write reports
        **not restored**, the run's most serious verdict, for a register that
        held its original value the whole time.

        A restore is a statement about where the register *is*, not about
        whether a write succeeded. Asking the register settles it, and it also
        means a control this run never managed to change cannot be reported as
        one it failed to change back.

        `word` is the snapshot's raw word, and where there is one it is the
        target: see `_write_back`.

        **Only on a confirmed cable.** Through a WiNet-S the read is the
        dongle's stale cache, which still shows the original after a write
        landed -- so "already holding" skipped the write and left the house
        changed while the report said otherwise (gerd, 2026-11-03: a
        forced-charging window start). Anywhere the transport is not known to
        be direct, the snapshot's word is always written.

        `by_block`: the snapshot's word came from the dongle's blocks, not its
        lone read (`Snapshot.from_block`), so the write is checked there too
        (`_write_back`).
        """
        await self._refresh(probe.component)
        if self.direct is True and await self._holds(probe, original, word):
            return RestoreResult(
                field=probe.field,
                original=original,
                readback=self._value(probe.field),
                restored=True,
                attempts=0,
                detail="already holding its original value",
            )

        detail: str | None = None
        for attempt in range(1, RESTORE_ATTEMPTS + 1):
            restored, detail = await self._write_back(
                probe, original, word, by_block=by_block
            )
            if restored:
                return RestoreResult(
                    field=probe.field,
                    original=original,
                    readback=self._value(probe.field),
                    restored=True,
                    attempts=attempt,
                    detail=detail,
                )
            if attempt < RESTORE_ATTEMPTS:
                await self.clock.sleep(RESTORE_PAUSE)
        if self.direct is not True and by_block:
            detail = (
                f"{detail}; through a WiNet-S this word is read back only in its "
                "blocks, which did not show it: read this register over the "
                "inverter's own port"
            )
        elif self.direct is not True:
            # Through a dongle nothing can be read back, and a refusal there is
            # not proof the register stayed put: a window write refused with
            # 0x04 through gerd's WiNet-S had landed. So this may be a register
            # that never changed (icefest, 2026-11-06: the cable later found
            # it holding its original) or one left changed. Say which read
            # settles it rather than leave "not restored" to be guessed at.
            detail = (
                f"{detail}; through a WiNet-S it cannot be read back, and a "
                "refused write has landed there before, so whether it changed is "
                "not known: read this register over the inverter's own port"
            )
        _LOGGER.warning(
            "capability test could not restore %s to %s: %s",
            probe.field,
            original,
            detail,
        )
        return RestoreResult(
            field=probe.field,
            original=original,
            readback=self._value(probe.field),
            restored=False,
            attempts=RESTORE_ATTEMPTS,
            detail=detail,
        )

    async def _block_word(self, probe: Probe) -> int | None:
        """Read one control's word inside the dump's block, or None.

        A WiNet-S answers a read by its first register: one that starts on a
        register it tracks gets the dongle's own copy, any other goes through
        to the inverter. At bar12 and gerd (2026-12-19) the dump's blocks held
        the cable's word at all 487 holding addresses, where reads of one
        register were wrong at 18 and 8 of them.

        A busy dongle's 0x04 is asked again like a lost read. None where the
        block never answered: there is then nothing to compare.
        """
        resolved = self.inverter.component(probe.component).resolved_fields.get(
            probe.field
        )
        if resolved is None:
            return None
        address = resolved.address
        for space, start, count, _why in DUMP_BANDS:
            if space != "holding" or not start <= address < start + count:
                continue
            first = start + (address - start) // BLOCK * BLOCK
            size = min(BLOCK, start + count - first)
            for attempt in (1, 2, 3):
                try:
                    words = await self.inverter.async_read_words("holding", first, size)
                except (ModbusError, TimeoutError, OSError) as err:
                    if refused(err) and not isinstance(err, SETTLES_NOTHING):
                        return None
                    if attempt < 3:
                        await self.clock.sleep(SNAPSHOT_PAUSE)
                    continue
                return words[address - first]
        return None

    async def _block_holds(self, probe: Probe, word: int | None) -> tuple[bool, str]:
        """Read a control back in the two blocks its snapshot word came from.

        The component's own block, the integration's poll, and the dump's
        block, each starting below the register where the map allows: the
        reads that agreed on the word in the preflight (`_agreed_word`). Both
        have to answer and show it; a lost read shows nothing, and is asked
        again (`SNAPSHOT_PAUSE`). Returns whether they did, and what each said.
        """
        if word is None:
            return False, "no word to look for"
        resolved = self.inverter.component(probe.component).resolved_fields.get(
            probe.field
        )
        if resolved is None:
            return False, "not in this map"
        wanted = resolved.field.decode([word])
        value = None
        for attempt in (1, 2, 3):
            if await self._refresh(probe.component):
                value = self._now(probe.field)
                break
            if attempt < 3:
                await self.clock.sleep(SNAPSHOT_PAUSE)
        block = await self._block_word(probe)
        seen = (
            ("no answer" if value is None else str(value))
            + " with its neighbours, "
            + ("no answer" if block is None else str(block))
            + " in the dump's block"
        )
        return value is not None and value == wanted and block == word, seen

    async def _holds(self, probe: Probe, original: float, word: int | None) -> bool:
        """Say whether the register is back where the snapshot found it.

        By its own word where the snapshot has one, because the decoded value
        goes through the scale this whole procedure exists to doubt. The
        decoded comparison is for a snapshot saved without words. Either way
        only a read that answered counts: after a lost one the component still
        holds what it read before the write.
        """
        if word is not None:
            return await self._raw(probe) == word
        if not await self._refresh(probe.component):
            return False
        current = self._value(probe.field)
        return current is not None and math.isclose(
            float(current), original, rel_tol=1e-6, abs_tol=1e-6
        )

    async def _write_back(
        self,
        probe: Probe,
        original: float,
        word: int | None,
        *,
        by_block: bool = False,
    ) -> tuple[bool, str | None]:
        """Write one control back, raw word first, and read it to check.

        The raw word, because writing the *value* back goes through the write
        scale, and a restore that depends on the scale is only as right as the
        scale. At fwitten's SH10RT-V112, 13074 stores the word it is handed
        where other houses multiply it by ten, so a scaled restore of 11880 W
        writes 1188 and leaves the inverter capped at 1.2 kW.

        The scaled write stays as the fallback, and the multiplying firmware is
        why: there the raw word is itself multiplied -- 10000 goes in as 100000
        and is refused with 0x04, or a small word lands ten times too high --
        and only the scaled write puts it back. Each attempt is checked against
        the snapshot's word, so whichever firmware this is, the register ends
        where it started and a wrong intermediate lasts one settle. With no
        factor known for 13074 the second write is a tenth of the word, the
        only other thing a firmware has been seen to want: the restore is the
        one writer that may try both, because it knows where the register has
        to end.

        Through a dongle the readback is a stale cache and proves nothing
        either way, so the write being taken is the evidence: the snapshot's
        word, accepted, is a restore. A refused word still falls through to
        the scaled write, and two refusals are a register not put back. With
        nothing read back, a raw word a multiplying firmware takes would land
        ten times off unseen, so anywhere but on a cable 13074 goes out at its
        measured factor alone, and a run that has none does not write it
        (`SCALE_UNKNOWN`). A snapshot saved without one gets its word, and
        a word the dongle refuses is followed by its tenth.

        **A word taken from the dongle's blocks is read back there**
        (`by_block`, `Snapshot.from_block`), anywhere the transport is not a
        confirmed cable: its lone read is the dongle's copy, 0 whatever the
        register holds, and the reads that gave the word are the ones that
        can confirm it (`_block_holds`). Not seen there, it is not back.
        """
        detail: str | None = None
        writes: list[Callable[[], Awaitable[str | None]]] = []
        measured = (
            probe.field == "export_power_limit" and self.export_write_scale is not None
        )
        if word is not None and not (self.direct is not True and measured):
            writes.append(lambda: self._write_word(probe, word))
        if probe.field == "export_power_limit" and not measured:
            tenth = export_scale.word_for(original, export_scale.MULTIPLIER)
            writes.append(lambda: self._write_word(probe, tenth))
        else:
            writes.append(lambda: self._write(probe, original))
        for write in writes:
            failure = await write()
            if failure is None and by_block and self.direct is not True:
                await self.clock.sleep(self.WRITE_SETTLE)
                held, seen = await self._block_holds(probe, word)
                if held:
                    return True, (
                        "written back through a WiNet-S and read back in its "
                        f"blocks ({seen}); its lone read is the dongle's copy, "
                        "so it was not read alone"
                    )
                detail = f"wrote it back but did not read it in its blocks ({seen})"
                continue
            if failure is None and self.direct is False:
                return True, (
                    "written back through a WiNet-S, which took the write; "
                    "its readback is a stale cache, so it was not read"
                )
            if failure is None:
                await self.clock.sleep(self.WRITE_SETTLE)
                await self._refresh(probe.component)
                if await self._holds(probe, original, word):
                    return True, None
                detail = (
                    "wrote it back but did not read it there; the last value read "
                    f"is {self._value(probe.field)!r}"
                )
            else:
                detail = f"the write {failure}"
        return False, detail

    # -- restart -------------------------------------------------------------

    async def _running_word(self) -> int | None:
        """Read the running state, treating a dropped link as a reading of nothing.

        During a stop the inverter may drop the connection entirely, so a
        connection error here is not a failure of the poll -- it is one of the
        two ways "not running" looks from this end. The two are counted
        separately, because a model whose stopped code differs would otherwise
        be indistinguishable from a hang.
        """
        try:
            await self.inverter.component("realtime_input").async_update()
        except (ModbusError, TimeoutError, OSError):
            return None
        value = self._value("running_state_raw")
        return None if value is None else int(value)

    async def _await_state(
        self, deadline: float, wanted: Callable[[int], bool], *, check: bool = False
    ) -> tuple[float | None, int | None, int]:
        """Poll the running state until it satisfies `wanted`, or time runs out.

        `check`: the wait is a check's watch, so it ends when the run is asked
        to stop. The restart's own wait does not: its inverter is stopped, and
        Home Assistant's stop starts it in a job of its own.
        """
        started = self.clock.monotonic()
        refused = 0
        self._tick(start=True)
        while self.clock.monotonic() - started < deadline:
            if check and self.stopped:
                break
            self._tick()
            word = await self._running_word()
            if word is None:
                refused += 1
            elif wanted(word):
                return self.clock.monotonic() - started, word, refused
            if check:
                await self._wait(RESTART_POLL)
            else:
                await self.clock.sleep(RESTART_POLL)
        return None, None, refused

    async def async_ensure_running(self) -> bool:
        """Start the inverter and keep trying. Safe to call from anywhere.

        The one method in this module a driver may call out of band, because it
        is what a shutdown hook and a repair flow both need: the inverter is
        never left stopped, whatever happened to the run that stopped it.

        **Waits on one deadline rather than re-sending on a short one.** An
        inverter takes minutes to boot -- about four for the reference SH10RT
        in daylight, over six in the dark -- and re-sending on a short cycle
        writes into a machine already doing what it was asked, then gives up
        while the state still reads `Starting`.

        So: send once, then watch. `Starting` and `Standby` are progress and
        earn nothing; only a state that still reads a *stop* after
        `RESTART_RESEND_AFTER` earns another command, in case the first was
        lost rather than slow.
        """
        if await self._write(START_WORD_PROBE, START_WORD) is not None:
            _LOGGER.warning("capability test: the start command itself was refused")
        started = self.clock.monotonic()
        last_sent = started
        seen_starting = False
        self._tick(start=True)

        while self.clock.monotonic() - started < RESTART_RUNNING_DEADLINE:
            self._tick()
            word = await self._running_word()
            self._last_state = word
            if is_running(word):
                self.snapshot.stopped_at = None
                return True
            if is_starting(word):
                # Taken and working on it. Never re-send into this.
                seen_starting = True
                last_sent = self.clock.monotonic()
            elif is_standby(word):
                # Left the stop: a night boot waits here for minutes before
                # Starting, and a re-send changes nothing (`is_standby`).
                last_sent = self.clock.monotonic()
            elif (
                word is not None
                and word in RUNNING_STATES_STOPPED
                and self.clock.monotonic() - last_sent > RESTART_RESEND_AFTER
            ):
                _LOGGER.warning(
                    "capability test: still stopped after %.0fs, sending start again",
                    RESTART_RESEND_AFTER,
                )
                await self._write(START_WORD_PROBE, START_WORD)
                last_sent = self.clock.monotonic()
            await self.clock.sleep(RESTART_POLL)

        _LOGGER.error(
            "capability test: the inverter has not reported a running state "
            "after %.0fs%s",
            RESTART_RUNNING_DEADLINE,
            " -- it was still starting, so it is most likely still booting"
            if seen_starting
            else "",
        )
        self._worst(5)
        return False

    async def _await_generation(self) -> tuple[float | None, int]:
        """Wait until the inverter is producing again, and time it.

        Its own loop rather than another `_await_state`, because the two read
        different components: the running state is in `realtime_input` and the
        DC power is in `fast_input`. Polling one while asking about the other
        reads whatever was last refreshed, which would have timed how long the
        stale value took to be believed.
        """
        started = self.clock.monotonic()
        refused = 0
        self._tick(start=True)
        while self.clock.monotonic() - started < RESTART_GENERATING_DEADLINE:
            self._tick()
            try:
                await self.inverter.component("fast_input").async_update()
            except (ModbusError, TimeoutError, OSError):
                refused += 1
            else:
                power = self._shown(PV_POWER)
                if power:
                    return self.clock.monotonic() - started, refused
            await self.clock.sleep(RESTART_POLL)
        return None, refused

    async def _restart(self) -> RestartResult | None:
        """Stop the inverter, start it again, and time all three transitions.

        See `RestartResult` for why these timings are worth publishing.

        Only an inverter that runs *now* is stopped. The pre-flight saw it
        running, but a run takes minutes and can empty the pack: after dark
        the inverter then goes to standby by itself, and a stop and start
        there leaves it where it was, which would be reported as an inverter
        that did not come back. A nearly empty pack alone is no reason to
        leave the restart out: inverters that still ran came back with one.
        """
        state = await self._running_word()
        if not is_running(state):
            label = None if state is None else RUNNING_STATES.get(state, hex(state))
            self._note(
                "no restart: the running state could not be read just before the stop"
                if label is None
                else f"no restart: the inverter was already in {label} before the "
                "stop, so it had nothing to come back to"
            )
            return None
        # What a failed restore left changed, and what someone else changed,
        # was changed before the stop: the restart cannot be blamed for it.
        changed = {
            row.field
            for row in self.last_restores or ()
            if not row.restored or row.changed_elsewhere
        }
        before = {
            name: value
            for name, value in self.snapshot.values.items()
            if name not in changed
        }
        self.snapshot.stopped_at = self.clock.monotonic()
        try:
            if self._on_snapshot is not None:
                await self._on_snapshot(self.snapshot)
            # Touched here rather than inside the write below, so that every
            # save the stop needs is done before it goes out.
            await self._touch(START_WORD_PROBE.field, STOP_WORD)
        except BaseException as err:
            # The stop is not sent: an inverter that runs on is no alarm.
            self.snapshot.stopped_at = None
            if not isinstance(err, Exception):
                raise
            # Nor is it raised: the run is complete and restored by now, and
            # an error here would end it without a report.
            _LOGGER.exception("capability test: the snapshot was not saved")
            self._note(
                "no restart: the snapshot could not be saved before the stop "
                f"({type(err).__name__}: {err}), and an inverter is not "
                "stopped without one"
            )
            return None

        self._step("stopping the inverter; the restart may take some minutes")
        # From here the stop may be on the wire, so nothing clears `stopped_at`
        # but a refusal over a cable or the inverter seen running: a
        # cancellation while the write waits for its answer leaves it set, as
        # a lost answer does, and the driver treats the inverter as possibly
        # stopped (the repair's start, exit 5).
        failure = await self._write(START_WORD_PROBE, STOP_WORD)
        if failure == REFUSED and self.direct is True:
            # Answered over a cable: the inverter said no, so nothing was
            # stopped. Through a dongle a 0x04 has landed before (wiki:
            # busy WiNet-S), so there it is no answer, as below.
            self.snapshot.stopped_at = None
            return RestartResult(
                None, None, None, None, 0, None, SKIPPED, f"the stop {failure}"
            )
        if failure is not None:
            # No answer is not a "no", nor is a dongle's refusal: the stop may
            # have landed. So the start
            # goes out and the inverter has to be seen running, or it is code 5.
            started = await self.async_ensure_running()
            return RestartResult(
                None,
                None,
                None,
                None,
                0,
                None,
                DROPPED,
                f"the stop {failure}; the start was sent, and the inverter "
                + ("was seen running" if started else "was not seen running"),
            )

        stopped, word, refused = await self._await_state(
            RESTART_STOP_DEADLINE, lambda value: value in RUNNING_STATES_STOPPED
        )
        await self.clock.sleep(RESTART_DWELL)

        self._step("starting the inverter; this may take some minutes")
        running_from = self.clock.monotonic()
        started = await self.async_ensure_running()
        running = self.clock.monotonic() - running_from if started else None
        if not started:
            return RestartResult(
                stopped,
                None,
                None,
                word,
                refused,
                None,
                DROPPED if self._last_state is None else INCONCLUSIVE,
                f"the inverter did not report running within "
                f"{RESTART_RUNNING_DEADLINE:.0f} s of the start; "
                + (
                    "its state could not be read at the end"
                    if self._last_state is None
                    else "it last reported "
                    + RUNNING_STATES.get(self._last_state, hex(self._last_state))
                )
                + "; run --start-only",
            )

        generating, more_refused = await self._await_generation()
        # Every component the snapshot covers: one left unread would compare
        # its pre-stop cache with the snapshot and call that surviving.
        answered = await self._refresh(
            *sorted(
                {
                    probe.component
                    for name in before
                    if (probe := self._probe_for(name)) is not None
                }
            )
        )
        # Compared explicitly against None rather than for truth. Half of these
        # registers legitimately hold zero, and `value or default` treats a
        # restored 0 % as a missing reading -- which reported a perfectly
        # preserved set of settings as lost.
        survived: bool | None = True if answered else None
        for name, value in before.items():
            now = self._value(name)
            if now is None:
                continue
            if not math.isclose(float(now), float(value), rel_tol=1e-6, abs_tol=1e-6):
                survived = False
                break
        return RestartResult(
            stopped_after=stopped,
            running_after=running,
            generating_after=generating,
            stop_word_seen=word,
            polls_refused_connection=refused + more_refused,
            settings_survived=survived,
            verdict=CONFIRMED if stopped is not None else INCONCLUSIVE,
            detail=None if stopped is not None else "it never reported a stopped state",
        )
