#!/usr/bin/env python3
# /// script
# requires-python = ">=3.13"
# dependencies = [
#     "sungrow-modbus==1.0.13b1",
#     "modbus-connection[tmodbus]==4.12.7",
# ]
# ///
"""Run the capability test against a real inverter, from a terminal.

This is one of the two drivers over `sungrow_modbus.capability_test`; the other is
the integration's own, which runs the same procedure from a device page as part
B of the diagnosis. Everything that decides a verdict lives in the library, so the
two cannot disagree about what a measurement means. What lives here is the
things a library has no business doing: opening a connection, asking a person a
question, writing files, and choosing an exit code.

**It writes to your inverter.** That is the point of it. The diagnosis beside it
runs it as its last step, and only when the person running the diagnosis said
yes to it; this file is the same test on its own, for the modes the diagnosis
never needs -- a dry run, a restore, a start, the export-scale question.

Start with `--dry-run`. It resolves every bound, picks every probe value and
prints exactly what it would write, without writing any of it.

Everything it needs is the published `sungrow-modbus` library, pinned in the
header above. The diagnosis's launchers fetch it through uv and hand everything
after `tests` to this file:

    ./diagnosis.sh tests 192.168.1.50 --dry-run       (Linux, macOS)
    diagnosis.cmd tests 192.168.1.50 --dry-run        (Windows)

In a checkout with the library installed, run it with Python directly:

    python python/sungrow_capability_test.py 192.168.1.50 --dry-run
    python python/sungrow_capability_test.py 192.168.1.50
    python python/sungrow_capability_test.py 192.168.1.50 --restore SNAPSHOT

Run it while the sun is up. Half the procedure measures what the inverter does
with the power it has, and in the dark there is nothing for it to do.
"""

from __future__ import annotations

import argparse
import asyncio
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
import json
import logging
import os
from pathlib import Path
import sys
from typing import Any

from modbus_connection import ModbusError
from modbus_connection.tmodbus import ModbusConnection
import probe
import probe_link

from sungrow_modbus import SungrowInverter, battery
from sungrow_modbus.capability_test import (
    CODES,
    DRY_RUN_MEANS,
    CapabilityTest,
    Options,
    Outcome,
    Snapshot,
    document,
    ledger,
)
from sungrow_modbus.diagnosis_document import attach_features, capability_test_block
from sungrow_modbus.document_privacy import stand_in
from sungrow_modbus.dump import CONTENTION_BACKOFF
from sungrow_modbus.hybrid_inverter import export_scale
from sungrow_modbus.prober import Prober
from sungrow_modbus.shield import shielded

_LOGGER = logging.getLogger("capability_test")

#: Exit 1 from `CODES`, named so the handler that returns it reads as what it
#: means rather than as a bare integer.
COULD_NOT_RUN = 1

#: What `--restore` returns internally on success, mapped to 0 before it reaches
#: a shell. Not 0 here: a *run* also succeeds with 0, and sharing the number
#: would sign an ordinary run off with "everything in the snapshot is back" --
#: a sentence about something it had not done.
RESTORED = -1

#: Cancelled at the last prompt, before anything was written.
CANCELLED = -2

#: The snapshot this process may leave the house described by: the one a
#: run writes, or the one `--restore` works from. An interrupt reads it, so
#: exit 5 is only ever "a snapshot is on disk", never a guess.
_SNAPSHOTS: list[Path] = []

#: What `--export-scale` has written without a snapshot, as a sentence for
#: the owner: an interrupt after it cannot say the house is as it was.
_UNSNAPSHOTTED: list[str] = []

#: The port and unit each run was started on, for the restore command an
#: interrupt prints.
_ENDPOINTS: list[tuple[int, int]] = []

#: The schema that admits `export_scale`. A merge stamps this number on an
#: older document and no higher: a higher one would claim what the merge did
#: not record, such as schema 24's "no step was lost".
EXPORT_SCALE_SCHEMA = 20
#: The schema that admits the `features` report, recomputed on every merge.
FEATURES_SCHEMA = 25


def _stamp() -> str:
    """Return a sortable timestamp for this run's filenames."""
    return datetime.now(tz=UTC).strftime("%Y%m%d-%H%M%S")


def _workspace() -> Path:
    """Return the directory this run's files belong in: `device-diagnosis/`.

    Anchored on the script, not the working directory, so a launcher, `make`
    and a plain `python` all land in the same place -- the folder that holds
    `scripts/`, two above this file. Nothing written there carries the serial or the
    address: the result block is anonymous by construction, and the snapshot
    holds register values. `.gitignore` covers both by name inside a checkout.
    """
    return Path(__file__).resolve().parents[2]


# -- asking ------------------------------------------------------------------

RESTART_QUESTION = """
The test can also stop the inverter and start it again, and time both.

  This writes 0xCE to register 13000, waits for the inverter to report a
  stopped state, then writes 0xCF to start it again. While it is stopped:

    * PV production stops. Everything it would have generated is lost.
    * The battery neither charges nor discharges.
    * Backup and off-grid output drop, so anything on that circuit loses
      power.
    * Home Assistant, the Sungrow app and anything else watching will see
      the inverter as unavailable, and automations may fire on that.
    * Measured so far: stopped within about 2 seconds, running again after
      3 to 4 minutes in daylight and over 6 at night, and generating up to
      20 seconds after that. The run waits up to 10 minutes for it and says
      how long it took.

  The inverter is never left stopped: if the start fails, this retries it on
  fresh connections and, failing that, prints the command to run.
"""


def _ask_restart(default: bool | None) -> bool:
    """Ask whether the run should include a stop and a start.

    Asked before anything is written, so the whole shape of the run is settled
    while it is still cheap to say no. `--restart` and `--no-restart` answer it
    in advance, which is what makes the script usable from another script.
    """
    if default is not None:
        return default
    if not sys.stdin.isatty():
        return False
    print(RESTART_QUESTION, file=sys.stderr)
    answer = input("  Do you permit the test to stop and restart the inverter? [y/N] ")
    return answer.strip().lower() in ("y", "yes")


def _ready(dry_run: bool) -> bool:
    """Wait for Enter before the first write, or say the run was cancelled.

    The questions are answered and nothing has been written yet: the last
    moment where stopping costs nothing. Skipped where nobody is at a
    terminal, so a scripted run with `--restart` or `--no-restart` goes ahead.
    """
    if not sys.stdin.isatty():
        return True
    what = "the dry run (it writes nothing)" if dry_run else "testing"
    try:
        input(f"\n  Press Enter to start {what}, or Ctrl+C to cancel. ")
    except (EOFError, KeyboardInterrupt):
        print("\n  Cancelled. Nothing was written to the inverter.", file=sys.stderr)
        return False
    return True


# -- reporting ---------------------------------------------------------------


def _cell(value: Any, unit: str = "") -> str:
    """Render one value for a table, and an absence as an absence."""
    if value is None:
        return "--"
    space = " " if unit and not unit.startswith(" ") else ""
    if isinstance(value, float):
        return f"{value:g}{space}{unit}"
    return f"{value}{space}{unit}"


def _unit(row: Any) -> str:
    """Watts for every observed power; nothing for a check that watches a word."""
    return "" if row.observable.endswith(("word", "answer")) else " W"


def _findings_section(outcome: Outcome) -> list[str]:
    """Render the findings, or say plainly that there were none.

    Both halves matter. A decade error is why this procedure exists, so it gets
    a table with the raw word beside the expected one and a column naming
    **which side** is implicated -- the library, if the map's scale disagrees
    with the specification, or the device, if they agree and the firmware
    stored something else anyway.

    And an empty findings list is stated as a sentence rather than left as a
    blank heading, because "no findings" and "this section did not run" look
    identical when the answer is nothing at all.
    """
    lines = ["## Findings", ""]
    if not outcome.findings:
        return [
            *lines,
            "Nothing came back off by a decade. Every register that was written "
            "held the word the specification says it should.",
            "",
        ]
    lines += [
        "| What | Register | Commanded | Seen | Ratio | Whose |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    lines += [
        f"| {row.verdict} | {row.register} "
        f"| {_cell(row.written, row.unit)} "
        f"| raw {_cell(row.raw_word)}, expected {_cell(row.expected_raw)} "
        f"| {_cell(row.ratio)} | {row.implicates or '--'} |"
        for row in outcome.probes
        if row in outcome.findings
    ]
    lines += [
        f"| {row.verdict} | {row.check} "
        f"| {_cell(row.commanded, ' ' + row.commanded_unit)} "
        f"| {_cell(row.during, ' W')} | {_cell(row.ratio)} | device |"
        for row in outcome.effects
        if row in outcome.findings
    ]
    return [*lines, ""]


def report(outcome: Outcome, *, title: str) -> str:
    """Render the run as markdown, worst news first.

    The order is the whole design of this function. A reader stops early, so
    anything the house is still carrying goes above the findings, the findings
    go above the tables, and what the run could *not* establish is a section of
    its own rather than an absence somebody has to notice.
    """
    lines = [f"# {title}", ""]
    means = _means(outcome.code, outcome.conditions.get("dry_run"))
    lines += [f"**{means}** (exit {outcome.code}).", ""]

    lines += ["## What is still changed", ""]
    if outcome.not_restored:
        lines += [
            "**The following registers were not put back.** Restore them with "
            "`--restore`, or set them by hand:",
            "",
            "| Register | Should be | Reads | Why |",
            "| --- | --- | --- | --- |",
        ]
        lines += [
            f"| `{row.field}` | {_cell(row.original)} | {_cell(row.readback)} "
            f"| {row.detail or ''} |"
            for row in outcome.not_restored
        ]
    elif outcome.conditions.get("dry_run"):
        lines.append("Nothing: this was a dry run, and nothing was written.")
    elif outcome.conditions.get("direct_connection") is True:
        lines.append(
            "Every setting this run touched was put back and read back at its "
            "original value."
        )
    else:
        lines.append(
            "Every setting this run changed was written back, and every write was "
            "taken. Nothing could be read back to prove it: this link is not known "
            "to be the inverter's own port."
        )
    lines.append("")

    lines += _findings_section(outcome)

    lines += ["## Readback", ""]
    if outcome.conditions.get("direct_connection") is False:
        # The caveat goes above the table rather than only in the notes,
        # because a reader skims a table and believes the word "matched".
        # Measured at gerd's: a dongle polled every 5 s for two
        # minutes never reported a value written over the cable, and the
        # figure it kept returning was hours old. So these verdicts describe
        # the dongle's cache, and no amount of waiting would change that.
        lines += [
            "> **Read through a WiNet-S, so this table is not evidence.** The "
            "dongle answers a stale word after forwarding a write, and it does "
            "not catch up: polled every 5 s for two minutes it never reported a "
            "value the cable confirmed. `matched` here means the cache agreed, "
            "`unchanged` cannot tell a dropped write from a stale read, and only "
            "the behavioural table below is unaffected.",
            "",
        ]
    lines += [
        "| Control | Reg | Per count | Wrote | Library read | Raw | Expected raw "
        "| Slope | Verdict |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    lines += [
        f"| `{row.field}` | {row.register} | {_cell(row.spec_units_per_count)} "
        f"{row.unit} | {_cell(row.written, row.unit)} "
        f"| {_cell(row.library_read, row.unit)} "
        f"| {_cell(row.raw_word)} | {_cell(row.expected_raw)} | {_cell(row.slope)} "
        f"| {row.verdict}{' -- ' + row.detail if row.detail else ''} |"
        for row in outcome.probes
    ]
    lines.append("")
    if "export_write_scale" in outcome.conditions:
        scale = outcome.conditions["export_write_scale"] or {}
        reason = f" ({scale['reason']})" if scale else ""
        factor = scale.get("written_at")
        if scale.get("write_units_per_count") is not None:
            said = (
                f"was written at the factor this inverter states: it {scale['answer']}"
            )
        elif scale.get("written_while_off"):
            said = (
                "could not be asked for its write factor, and was written as "
                "handed for its readback alone, with feed-in limitation off"
            )
        elif factor is not None:
            said = (
                "could not be asked for its write factor, and was written at "
                "the one measured on this firmware: it " + export_scale.ANSWERS[factor]
            )
        elif outcome.conditions.get("simulated"):
            said = "was written as handed: a simulator stores the word it is given"
        else:
            said = "was not written: its write factor is not known on this firmware"
        lines += [f"`export_power_limit` {said}{reason}.", ""]

    if outcome.effects:
        lines += [
            "## What the inverter actually did",
            "",
            "| Check | Observable | Commanded | Before | During | After | Drift "
            "| Verdict |",
            "| --- | --- | --- | --- | --- | --- | --- | --- |",
        ]
        lines += [
            f"| {row.check} | {row.observable} "
            f"| {_cell(row.commanded, ' ' + row.commanded_unit)} "
            f"| {_cell(row.before, _unit(row))} ±{_cell(row.before_mad)} "
            f"| {_cell(row.during, _unit(row))} ±{_cell(row.during_mad)} "
            f"| {_cell(row.after, _unit(row))} ±{_cell(row.after_mad)} "
            f"| {_cell(row.drift, _unit(row))} "
            f"| {row.verdict}{' -- ' + row.detail if row.detail else ''} |"
            for row in outcome.effects
        ]
        lines.append("")

    if outcome.restart is not None:
        restart = outcome.restart
        lines += [
            "## The restart",
            "",
            "Numbers this project has not had before: how long a Modbus stop and "
            "start actually takes on this model.",
            "",
            f"* stopped after **{_cell(restart.stopped_after, ' s')}**",
            f"* running again after **{_cell(restart.running_after, ' s')}**",
            f"* generating again after **{_cell(restart.generating_after, ' s')}**",
            "* polls that could not connect at all: "
            f"{restart.polls_refused_connection}",
            f"* settings survived the restart: {_cell(restart.settings_survived)}",
            "",
        ]

    lines += ["## Conditions", ""]
    lines += [f"* {key}: {value}" for key, value in outcome.conditions.items()]
    lines.append("")

    lines += ["## What this run could not establish", ""]
    if outcome.unestablished:
        lines += [f"* {sentence}" for sentence in outcome.unestablished]
    else:
        lines.append("Every check the procedure knows how to make, it made.")
    lines.append("")
    return "\n".join(lines)


def summarise(outcome: Outcome) -> str:
    """Render the few lines a person reads in the terminal."""
    counted: dict[str, int] = {}
    for row in outcome.probes:
        counted[row.verdict] = counted.get(row.verdict, 0) + 1
    parts = [f"{count} {verdict}" for verdict, count in sorted(counted.items())]
    if parts:
        return ", ".join(parts)
    # A forced startup or a restart writes and has no readback row.
    wrote = outcome.effects and not outcome.conditions.get("dry_run")
    return "no readback to count" if wrote else "nothing was written"


# -- connecting and running --------------------------------------------------


class _Terminal:
    """Progress lines, and a dot per `WAIT_TICK` while a restart is waited out.

    The dots share a line, so the next progress line first ends it.
    """

    def __init__(self) -> None:
        self._dotted = False

    def progress(self, fraction: float, label: str) -> None:
        self.end()
        print(f"  [{fraction:>4.0%}] {label}", file=sys.stderr)

    def dot(self) -> None:
        print("." if self._dotted else "  .", end="", file=sys.stderr, flush=True)
        self._dotted = True

    def end(self) -> None:
        if self._dotted:
            print(file=sys.stderr)
            self._dotted = False


async def _connect(host: str, port: int, unit_id: int, timeout: float) -> Any:
    """Open one connection and return it with its unit handle."""
    connection = ModbusConnection(probe_link.link_params(host, port), timeout=timeout)
    return connection, connection.for_unit(unit_id)


#: Attempts at each of the two opening reads, and the pause between them.
#:
#: Both need them, and for the same reason. The library treats a *lost
#: connection* as fatal to a whole poll -- rightly, since retrying the
#: remaining components would only multiply the timeout -- so one dropped read
#: propagates all the way out here. On a house where something else is already
#: polling the inverter, which is every house worth running this on, that is a
#: moment rather than a state: the second attempt normally succeeds.
#:
#: Measured. The first daylight run against the reference SH10RT died on
#: `read_input_registers(5010, 25): Connection lost before response was
#: received` during this very call, with the YAML package polling alongside,
#: and the identical read answered immediately afterwards.
#: Escalating, and the last step is the load-bearing one. A Sungrow grants very
#: few sessions and reclaims them slowly: `doc/development.yaml` records that
#: after the link starts refusing, **90 seconds of quiet** is what fixes it.
#: Retrying three seconds apart therefore does not retry at all -- it spends
#: four attempts inside the window where nothing can work, which is exactly
#: what the first daylight run did, failing at 5010, then 5114, then 5241,
#: each attempt getting a little further into a poll before the link dropped.
OPENING_BACKOFF = CONTENTION_BACKOFF


async def _retrying(what: str, read: Callable[[], Awaitable[Any]]) -> Any:
    """Run one opening read, backing off far enough to outlast contention."""
    attempts = len(OPENING_BACKOFF) + 1
    for attempt in range(1, attempts + 1):
        try:
            return await read()
        except (ModbusError, TimeoutError, OSError) as err:
            if attempt > len(OPENING_BACKOFF):
                raise
            pause = OPENING_BACKOFF[attempt - 1]
            _LOGGER.warning(
                "%s attempt %d of %d failed (%s), waiting %.0fs -- a Sungrow "
                "grants few sessions and wants quiet to reclaim them",
                what,
                attempt,
                attempts,
                err,
                pause,
            )
            await asyncio.sleep(pause)
    return None


async def _prepare(inverter: SungrowInverter) -> None:
    """Read identity and every tier, retrying both against a contended link."""
    await _retrying("identity", inverter.async_update_identity)
    await _retrying("first full read", inverter.async_update)


#: The one component a restore reads before it writes: the battery settings,
#: where `soc_pair_order` finds the current minimum and maximum state of charge
#: to order the pair so they never cross. Every other control the restore
#: re-reads itself, one component at a time, just before putting it back.
RESTORE_READS = "fast_holding"


async def _prepare_restore(inverter: SungrowInverter) -> None:
    """Read what a restore needs, and nothing else.

    Not the full poll: on a contended link it costs minutes of back-off, and
    every minute of it is a minute the house stays changed.
    """
    await _retrying("identity", inverter.async_update_identity)
    await _retrying("battery settings", inverter.component(RESTORE_READS).async_update)


def _restore_command(args: argparse.Namespace, snapshot: Path | str) -> str:
    """Return the command that puts `snapshot` back, as a person types it."""
    return (
        f"{probe.launcher()} tests {args.host} --port {args.port} "
        f"--unit {args.unit} --restore {probe.quoted(snapshot)}"
    )


def interrupted_command(snapshot: Path) -> str:
    """Return the restore command after an interrupt, the host a placeholder.

    The port and the unit are the run's own: an inverter a WiNet-S serves on
    516 alone is not reached on the default port.
    """
    port, unit = _ENDPOINTS[-1] if _ENDPOINTS else (502, 1)
    return (
        f"{probe.launcher()} tests <host> --port {port} --unit {unit} "
        f"--restore {probe.quoted(snapshot)}"
    )


def _save(directory: Path, stamp: str, name: str, text: str) -> Path:
    """Write one of this run's files, flushed to the disk before returning."""
    return probe.save_file(directory / f"{stamp}-{name}", text)


async def _restore_run(args: argparse.Namespace) -> int:
    """Connect, read what a restore needs, and put the snapshot back.

    Exit 5 for anything that keeps the device from being reached, never 1:
    the snapshot on disk says the house may be changed, and 1 says nothing
    ran. The snapshot is kept and the command to repeat is printed.
    """
    snapshot = Path(args.restore)
    _SNAPSHOTS.append(snapshot)
    try:
        saved = Snapshot.from_dict(json.loads(snapshot.read_text(encoding="utf-8")))
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as err:
        # Exit 5 as well: the file was written before a run's first write, so
        # the house may carry that run's values and nothing here can say.
        print(
            f"\n--restore: {snapshot} cannot be read as a snapshot "
            f"({type(err).__name__}: {err}), so nothing was written and nothing "
            "is known to be back. Keep the file. What the run changed is in its "
            "report, under what it wrote; set those back by hand, in the "
            "inverter's own app or on its display.",
            file=sys.stderr,
        )
        return 5
    try:
        connection, unit = await _connect(args.host, args.port, args.unit, args.timeout)
        try:
            inverter = SungrowInverter(unit)
            await _prepare_restore(inverter)
            return await _restore_mode(inverter, args, saved)
        finally:
            await connection.close()
    except (ModbusError, TimeoutError, OSError) as err:
        print(f"\n{err}", file=sys.stderr)
        print(
            "\nThe inverter could not be reached, so nothing in the snapshot is "
            "known to be back, and the house may still carry the test's values. "
            "A Sungrow grants few Modbus sessions and wants about 90 seconds of "
            "quiet to reclaim them: stop whatever else is polling it, then run "
            "this again -- it is safe to repeat:\n  "
            + _restore_command(args, snapshot),
            file=sys.stderr,
        )
        print(f"\nThe snapshot is kept: {snapshot}", file=sys.stderr)
        return 5


async def _restore_mode(
    inverter: SungrowInverter, args: argparse.Namespace, saved: Snapshot
) -> int:
    """Put a saved snapshot back, and report what could not be put back.

    The way out of a run that died halfway. Idempotent by construction: over
    a cable it reads each register before writing it, so running it when
    nothing is actually wrong costs one read per control and changes nothing.
    Through a WiNet-S it writes back only what the run touched, and writes it
    whatever the dongle's cache says.
    """
    terminal = _Terminal()
    run = CapabilityTest(inverter, on_wait=terminal.dot)
    if saved.stopped_at is not None:
        print(
            "This snapshot was taken with the inverter stopped. Starting it "
            "before anything else; this may take some minutes.",
            file=sys.stderr,
        )
        started = await run.async_ensure_running()
        terminal.end()
        if not started:
            # The snapshot is kept: it is the record that the house may be
            # changed, and a settings restore cannot make the inverter run.
            print(
                "\nThe inverter was not seen running again. Start it by hand "
                "(or check it is booting), then run this again -- it is safe "
                "to repeat.",
                file=sys.stderr,
            )
            return 5
    with probe.interrupted(
        lambda: _all_back(run),
        lambda: Path(args.restore).unlink(missing_ok=True),
    ):
        results = await shielded(run.async_restore(saved), "capability test")
    for row in results:
        mark = "restored" if row.restored else "COULD NOT RESTORE"
        print(f"  {row.field}: {mark} ({row.attempts} attempts)")
    missing = [row.field for row in results if not row.restored]
    if missing:
        print(
            f"\n{len(missing)} register(s) would not take the write: "
            f"{', '.join(missing)}. Check that nothing else is polling "
            "the inverter, then run this again -- it is safe to repeat.",
            file=sys.stderr,
        )
        return 5
    # Everything is back, so the snapshot has done its job; left behind it
    # would turn the next look into a false alarm.
    Path(args.restore).unlink(missing_ok=True)
    print(
        f"\nPut {len(results)} register(s) back"
        + (
            ", and read each one to check it took."
            if run.direct is True
            else ". This link is not known to be the inverter's own port, so "
            "nothing could be read back to check it."
        ),
        file=sys.stderr,
    )
    return RESTORED


def _unsnapshotted(how: str) -> str:
    """Return what to tell the owner of a house `--export-scale` may have changed."""
    return (
        f"{how} after a write, and this mode keeps no snapshot: "
        f"{_UNSNAPSHOTTED[-1]} Check both by hand, in the inverter's own app or "
        "on its display."
    )


async def _export_scale_mode(
    inverter: SungrowInverter, args: argparse.Namespace, serial: str | None
) -> int:
    """Ask how this firmware writes 13074, and nothing else.

    At most one write, chosen so that it changes nothing on either known
    firmware -- `sungrow_modbus.hybrid_inverter.export_scale` has the argument. With
    `--enable-export-limit` it may switch feed-in limitation on for that one
    write, and only where the limit already held caps nothing. Exit 0 with an
    answer, 3 without one, 5 if anything was left changed.
    """
    try:
        result = await export_scale.async_probe(
            inverter,
            lift_mode=args.enable_export_limit,
            dry_run=args.dry_run,
            on_write=_UNSNAPSHOTTED.append,
        )
    except (ModbusError, TimeoutError, OSError) as err:
        if not _UNSNAPSHOTTED:
            raise
        print(f"\n{err}\n\n{_unsnapshotted('Stopped')}", file=sys.stderr)
        return 5
    # It returned, so it has read both registers back: `left_changed` says
    # what an interrupt could only have guessed.
    _UNSNAPSHOTTED.clear()
    answer = export_scale.ANSWERS[result.write_units_per_count]
    print(f"\n13074 write scale: {answer}", file=sys.stderr)
    print(f"  held     {result.held} W", file=sys.stderr)
    if result.wrote is not None:
        print(f"  wrote    {result.wrote}", file=sys.stderr)
        print(f"  answer   {result.response}", file=sys.stderr)
    if result.mode_lifted:
        print(
            "  feed-in limitation was lifted for the write and put back",
            file=sys.stderr,
        )
    print(f"  because  {result.reason}", file=sys.stderr)
    if args.merge_into and not args.dry_run:
        try:
            path = _merge(
                Path(args.merge_into),
                "export_scale",
                # The date of this run: the block is usually merged into a
                # reading taken on another day.
                {
                    **export_scale.document(result),
                    "read_on": datetime.now().astimezone().date().isoformat(),
                },
                serial,
                args.host,
            )
        except (OSError, ValueError) as err:
            print(f"\nNOT merged into {args.merge_into}: {err}", file=sys.stderr)
        else:
            print(f"\nWrote:\n  {path}  (send this)", file=sys.stderr)
    if result.left_changed:
        return 5
    return 0 if result.write_units_per_count is not None else 3


async def _start_only_mode(inverter: SungrowInverter) -> int:
    """Start the inverter and wait for it, and nothing else.

    The command every failure path names, including as the recovery to type
    when an inverter has not come back.
    """
    # Writing 0xCF to an inverter that is already running is a no-op, so this
    # doubles as a way to prove the write path to register 13000 works before
    # trusting it with a stop.
    terminal = _Terminal()
    run = CapabilityTest(inverter, on_wait=terminal.dot)
    print("Starting the inverter; this may take some minutes.", file=sys.stderr)
    started = await run.async_ensure_running()
    terminal.end()
    print(
        "the inverter reports a running state"
        if started
        else "the inverter has NOT reported a running state",
        file=sys.stderr,
    )
    return 0 if started else 5


def _all_back(run: CapabilityTest) -> bool:
    """Whether an interrupted run's restore put everything back, the start included."""
    rows = run.last_restores
    return (
        rows is not None
        and all(row.restored for row in rows)
        and run.snapshot.stopped_at is None
    )


async def _run(args: argparse.Namespace) -> int:
    """Do the whole thing, and return the exit code."""
    _ENDPOINTS.append((args.port, args.unit))
    if args.restore:
        return await _restore_run(args)

    directory = _workspace()
    stamp = _stamp()
    snapshot_path = directory / f"{stamp}-snapshot.json"
    _SNAPSHOTS.append(snapshot_path)

    connection, unit = await _connect(args.host, args.port, args.unit, args.timeout)
    inverter = SungrowInverter(unit)
    try:
        await _prepare(inverter)
        serial = inverter.serial_number

        if args.start_only:
            return await _start_only_mode(inverter)

        if args.export_scale:
            return await _export_scale_mode(inverter, args, serial)

        # The forced startup mode starts from standby and restarts nothing.
        # `getattr` here and for the timed windows below: a caller that builds
        # its own Namespace need not name the newer flags.
        forced_startup = getattr(args, "forced_startup", False)
        restart = False if forced_startup else _ask_restart(args.restart)
        # A simulator has no house to protect, and `make controltest-sim` is
        # run from a terminal; waiting there for Enter would only be in the way.
        # `--yes` is consent given before the run: the diagnosis asks it among its
        # questions, a quarter of an hour before this point, and runs unattended.
        if not (args.simulated or args.yes) and not _ready(args.dry_run):
            return CANCELLED

        async def keep(snapshot: Snapshot) -> None:
            # On the disk, not in a cache, before the write it was taken to
            # undo: a power cut between the two leaves `--restore` nothing.
            _save(
                directory,
                stamp,
                "snapshot.json",
                json.dumps(snapshot.to_dict(), indent=2),
            )

        options = Options(
            ems_heartbeat=getattr(args, "ems_heartbeat", False),
            clock=getattr(args, "clock", False),
            allow_dark=args.allow_dark,
            enable_export_limit=args.enable_export_limit,
            cut_pv=args.cut_pv,
            charge_window=getattr(args, "charge_window", False),
            discharge_window=getattr(args, "discharge_window", False),
            import_limit=getattr(args, "import_limit", False),
            # `--restart-only` is a request to restart, so it implies it rather
            # than quietly measuring nothing when the question is declined.
            restart=restart or args.restart_only,
            restart_only=args.restart_only,
            forced_startup=forced_startup,
            simulated=args.simulated,
            dry_run=args.dry_run,
        )
        print(
            f"Writing to {args.host}:{args.port}, unit {args.unit}. "
            f"{'Nothing will be written: this is a dry run.' if args.dry_run else ''}",
            file=sys.stderr,
        )
        terminal = _Terminal()
        # A pack on its own unit is what the inverter's registers cannot show,
        # and with an SBR's capacity it sets the battery's write bounds from
        # the datasheet, as the integration does.
        pack_unit = await battery.probe_units(Prober(connection.for_unit, args.unit))
        run = CapabilityTest(
            inverter,
            options=options,
            on_progress=terminal.progress,
            on_wait=terminal.dot,
            # A dry run writes nothing, so there is nothing to put back and no
            # before-state worth keeping.
            on_snapshot=None if args.dry_run else keep,
            sungrow_pack=pack_unit is not None,
        )
        with probe.interrupted(
            lambda: _all_back(run), lambda: snapshot_path.unlink(missing_ok=True)
        ):
            outcome = await run.async_run()
    finally:
        await connection.close()

    # Removed only once everything is back and read back; anything else keeps
    # it, and the hint below names it.
    if not outcome.not_restored and outcome.code != 5:
        snapshot_path.unlink(missing_ok=True)

    title = f"Capability test -- {inverter.model or 'unknown model'}"
    # Printed rather than saved: the one file a run writes is the result block,
    # and this is the same result for a person to read now. The stand-in, not
    # the serial, so a pasted transcript carries nothing that identifies a house.
    print(
        "\n"
        + report(outcome, title=f"{title} ({stand_in(serial) if serial else 'anon'})"),
        file=sys.stderr,
    )
    block = document(outcome)

    # A file that cannot be written is not a link that failed, and after a
    # whole run it must not be reported as one: the outer handler's "nothing
    # ran -- could not connect" was printed beneath a complete report. The
    # outcome stands and keeps its exit code; what was not written is said.
    paths: list[Path] = []
    unwritten: list[str] = []
    try:
        paths.append(
            _save(directory, stamp, "capability_test.json", json.dumps(block, indent=2))
        )
    except OSError as err:
        unwritten.append(f"the result block, beside the script: {err}")
    if args.merge_into:
        try:
            paths.append(
                _merge(
                    Path(args.merge_into),
                    "capability_test",
                    block,
                    serial,
                    args.host,
                    replace=args.replace,
                )
            )
        except (OSError, ValueError) as err:
            kept = f"; the result is in {paths[0]}" if paths else ""
            unwritten.append(f"the merge into {args.merge_into}: {err}{kept}")

    # The count alone: what the run could not establish is a section of the
    # report printed above, and saying it twice buried the files list.
    print(f"\n{summarise(outcome)}", file=sys.stderr)
    print("\nWrote:", file=sys.stderr)
    for path in paths:
        print(f"  {path}  (send this)", file=sys.stderr)
    for what in unwritten:
        print(f"  NOT WRITTEN: {what}", file=sys.stderr)
    if snapshot_path.exists():
        print(
            f"  {snapshot_path}  (the before-state; --restore takes it)",
            file=sys.stderr,
        )
    if outcome.not_restored:
        print(
            "\nSomething was not put back. Run:\n  "
            + _restore_command(args, snapshot_path),
            file=sys.stderr,
        )
    return outcome.code


def _caller_path(value: str) -> Path:
    """Resolve a path argument the way the person typing it meant it.

    The launchers change into their own folder before starting this, so a
    relative path is resolved against the directory they were started from,
    which they pass as `SUNGROW_CALLER_DIR`.
    """
    path = Path(value).expanduser()
    if path.is_absolute():
        return path
    return Path(os.environ.get("SUNGROW_CALLER_DIR", os.getcwd())) / path


def _fold_capability_test(
    document_data: dict[str, Any], block: dict[str, Any]
) -> dict[str, Any]:
    """Fold this run into the document's kept runs, and return the result.

    One run answers only what its moment allowed, so a run at noon and one
    after dark merged into the same file are both kept, each dated
    (`sungrow_modbus.capability_test.ledger`). A block already there with no
    date of its own is dated by the document's `read_at`. Runs that cannot
    fold -- another transport, a simulator beside a house -- raise
    ValueError, which `--replace` answers.
    """
    readings = (document_data.get("readings") or {}).get("values")
    runs = []
    existing = capability_test_block(document_data)
    if existing is not None:
        runs = ledger.unfold(
            existing, read_at=document_data.get("read_at"), readings=readings
        )
    runs.append({"read_at": datetime.now(UTC).isoformat(), "block": block})
    try:
        return ledger.fold(runs, readings=readings)
    except ValueError as err:
        raise ValueError(
            f"{err}; pass --replace to put this run in place of the kept ones"
        ) from err


def _merge(
    target: Path,
    key: str,
    block: dict[str, Any],
    serial: str | None,
    host: str,
    *,
    replace: bool = False,
) -> Path:
    """Fold the block into an existing diagnosis document, and refuse to leak.

    The block is anonymous by construction -- register numbers, chosen values,
    words that came back -- so there is nothing in it for a redaction step to
    miss. This checks anyway, and **refuses to write** rather than publishing on
    the assumption: a refusal costs somebody a minute, and the alternative costs
    somebody else their serial number in a public repository forever.

    A refusal is a ValueError, which the caller reports beside the outcome: a
    run that left something changed still has to end in 5 and say so.
    """
    text = json.dumps(block)
    if serial and serial in text:
        raise ValueError(f"refusing to merge: the block contains the serial ({target})")
    if probe.names_address(text, host):
        raise ValueError(
            f"refusing to merge: the block contains the address ({target})"
        )

    document_data = json.loads(target.read_text(encoding="utf-8"))
    schema = document_data.get("schema", 0)
    admitted = EXPORT_SCALE_SCHEMA if key == "export_scale" else 0
    if schema < admitted:
        # The schema says what a document *can* carry, so a reader takes the
        # block's absence as "not asked". The number before the one that
        # admits the block differs from it by that block alone, so it is
        # stamped; anything older lacks fields the number promises, so it is
        # diagnosed again instead. Never a number past the block's own: that
        # would claim what this merge did not record.
        if schema < admitted - 1:
            raise ValueError(
                f"refusing to merge: {target} is at schema "
                f"{document_data.get('schema')}, too old to be stamped {admitted}"
            )
        document_data["schema"] = admitted
    if key == "capability_test" and not replace:
        block = _fold_capability_test(document_data, block)
        # A document from before 25 kept the block under its old key; the
        # fold carried it, so it is not left behind as a second block.
        document_data.pop("control_test", None)
    document_data[key] = block
    if document_data.get("schema", 0) >= FEATURES_SCHEMA:
        # The report summarises the blocks, so a new block means a new report.
        attach_features(document_data)
    return probe.save_file(target, json.dumps(document_data, indent=2) + "\n")


def _say_drops(drops: probe_link.LinkDrops) -> None:
    """One line about the dropped connections, if there were any."""
    sentence = probe_link.link_drops_sentence(drops.count, "run")
    if sentence:
        print("\n" + sentence, file=sys.stderr)


def _means(code: int, dry_run: bool | None) -> str:
    """Return the sentence for an exit code; a dry run's 0 says what it did."""
    return DRY_RUN_MEANS if dry_run and code == 0 else CODES[code]


def _parser() -> argparse.ArgumentParser:
    """Return the command line, which the diagnosis also builds its run from."""
    parser = argparse.ArgumentParser(
        description="Write each control, read it back, and check the scale.",
        epilog="Start with --dry-run. It writes nothing.",
    )
    parser.add_argument("host", help="the inverter's address")
    parser.add_argument("--port", type=int, default=502)
    parser.add_argument("--unit", type=int, default=1)
    parser.add_argument("--timeout", type=float, default=10.0)
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="resolve everything and write nothing",
    )
    parser.add_argument(
        "--allow-dark",
        action="store_true",
        help="run without PV; the behavioural half will establish nothing",
    )
    parser.add_argument(
        "--enable-export-limit",
        action="store_true",
        help="turn feed-in limitation on for the test, and off again afterwards",
    )
    parser.add_argument(
        "--cut-pv",
        action="store_true",
        help="cut PV generation through register 31211 for about a minute, and "
        "watch DC power fall to zero; where the inverter has the register",
    )
    parser.add_argument(
        "--charge-window",
        action="store_true",
        help="write a forced-charging window around the inverter's clock and "
        "watch the battery start charging, from the grid if there is no sun; "
        "every word of the schedule is put back afterwards",
    )
    parser.add_argument(
        "--discharge-window",
        action="store_true",
        help="move the weekday and weekend discharge windows away from now and "
        "watch the battery stop discharging; every word is put back afterwards",
    )
    parser.add_argument(
        "--import-limit",
        action="store_true",
        help="cap grid import through register 32998 during a short forced "
        "charge, from the grid if there is no sun, and watch import meet the "
        "cap; then record which limits the inverter refuses. The limit is put "
        "back afterwards",
    )
    parser.add_argument(
        "--ems-heartbeat",
        action="store_true",
        help="charge the battery under External EMS for about 40 s, from the "
        "grid if there is no sun, and watch the inverter end the charge by "
        "itself when register 13080, the heartbeat, runs out; the EMS mode, "
        "the command and the power are put back afterwards",
    )
    parser.add_argument(
        "--clock",
        action="store_true",
        help="set the inverter's clock (5000-5005) a minute ahead for about 15 "
        "seconds, watch it run on from there, and give it its own offset back",
    )
    restart = parser.add_mutually_exclusive_group()
    restart.add_argument(
        "--restart",
        dest="restart",
        action="store_true",
        default=None,
        help="stop and start the inverter, and time it, without asking",
    )
    restart.add_argument(
        "--no-restart",
        dest="restart",
        action="store_false",
        help="skip the restart without asking",
    )
    parser.add_argument(
        "--start-only",
        action="store_true",
        help="just start the inverter and confirm it runs; the recovery command",
    )
    parser.add_argument(
        "--restart-only",
        action="store_true",
        help="measure the stop and start and nothing else; writes no control",
    )
    parser.add_argument(
        "--forced-startup",
        action="store_true",
        help="with the inverter in low-SoC standby (battery at its minimum, no "
        "PV), write 0xAA to 13017 and watch it start, then 0x55 and watch it "
        "sleep, and do nothing else",
    )
    parser.add_argument(
        "--export-scale",
        action="store_true",
        help="ask how this firmware writes 13074 (times ten, or as handed) with "
        "one write that changes nothing on either, and do nothing else",
    )
    parser.add_argument(
        "--simulated",
        action="store_true",
        help="stamp the report as evidence about nothing; for a simulator",
    )
    parser.add_argument(
        "--restore", help="put a saved snapshot back, and do nothing else"
    )
    parser.add_argument(
        "--merge-into",
        help="fold the result into an existing diagnosis document, beside the "
        "runs it already carries",
    )
    parser.add_argument(
        "--replace",
        action="store_true",
        help="with --merge-into: put this run in place of the runs already there",
    )
    parser.add_argument(
        "--yes",
        action="store_true",
        help="consent was given already; start without waiting for Enter",
    )
    return parser


def _resolve_paths(args: argparse.Namespace) -> bool:
    """Resolve the path arguments, and say whether every one is there.

    Checked before anything connects: a document that is not there would
    otherwise surface after a whole run, restart included, and be reported as
    a link that never came up.
    """
    for name in ("merge_into", "restore"):
        if (value := getattr(args, name)) is None:
            continue
        path = _caller_path(value)
        if not path.is_file():
            print(f"--{name.replace('_', '-')}: no such file: {path}", file=sys.stderr)
            return False
        setattr(args, name, str(path))
    return True


async def async_main(args: argparse.Namespace, drops: probe_link.LinkDrops) -> int:
    """Run with parsed arguments inside a running loop, and return the exit code.

    The diagnosis's way in: it already has a loop and its own count of dropped
    connections, so this takes both rather than starting either.
    """
    try:
        code = await _run(args)
    except (ModbusError, TimeoutError, OSError) as err:
        # Exit 1 exists for exactly this: `_retrying` re-raises once it has
        # spent 5, 20, 45 and 90 seconds of backoff, and the most common
        # failure this project documents must not end in a traceback. The exit
        # codes are printed as the last line precisely because a pasted
        # transcript loses `$?`, and a stack trace defeats that where it is
        # needed most.
        #
        # Measured against a house over a VPN whose Home Assistant
        # was polling: `read_input_registers(5114, 2): Connection lost before
        # response was received` -- 5114 being one of the three addresses
        # where such a run dies: the progressive signature of session
        # exhaustion in `.wiki/wiki/concepts/contention.md`.
        print(f"\n{err}", file=sys.stderr)
        print(
            "\nA Sungrow grants few Modbus sessions and wants about 90 seconds "
            "of quiet to reclaim them. If something else is polling this "
            "inverter -- a Home Assistant, another diagnosis -- stop it and try "
            "again; reads that die a little further into the poll each time "
            "are contention, not a broken register.",
            file=sys.stderr,
        )
        _say_drops(drops)
        print(f"\nexit {COULD_NOT_RUN}: {CODES[COULD_NOT_RUN]}", file=sys.stderr)
        return COULD_NOT_RUN
    _say_drops(drops)
    if code == CANCELLED:
        print(
            f"\nexit {COULD_NOT_RUN}: nothing ran -- cancelled before anything "
            "was written",
            file=sys.stderr,
        )
        return COULD_NOT_RUN
    if code == RESTORED:
        # A restore is not a run, so it does not get a run's verdict. Saying
        # "every planned check ran" after putting things back would be a
        # sentence about something that did not happen.
        print("\nexit 0: everything in the snapshot is back", file=sys.stderr)
        return 0
    print(f"\nexit {code}: {_means(code, args.dry_run)}", file=sys.stderr)
    return code


def main(argv: list[str] | None = None) -> int:
    """Parse arguments and run."""
    probe.use_utf8_console()
    parser = _parser()
    args = parser.parse_args(argv)
    if args.restore and args.dry_run:
        # Nothing would be written, and through a WiNet-S, where nothing can be
        # read back, every register would still be reported as put back.
        parser.error("--restore has no dry run: it writes only what differs")
    if args.export_scale and args.simulated and args.merge_into:
        # A simulator stores raw words: its answer in a document would read as
        # a measurement of that firmware.
        parser.error("--export-scale --simulated cannot be merged into a document")
    if not _resolve_paths(args):
        return 2
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stderr)
    drops = probe_link.count_link_drops()
    try:
        return probe.run(async_main(args, drops))
    except KeyboardInterrupt:
        _say_drops(drops)
        left = [path for path in _SNAPSHOTS if path.exists()]
        if _UNSNAPSHOTTED:
            print(f"\n{_unsnapshotted('Interrupted')}", file=sys.stderr)
            return 5
        if not left:
            print("\nInterrupted. Nothing is left changed.", file=sys.stderr)
            return COULD_NOT_RUN
        print(
            "\nInterrupted. The snapshot is still on disk, so the house may "
            f"still carry this run's values: run\n  {interrupted_command(left[-1])}",
            file=sys.stderr,
        )
        return 5


if __name__ == "__main__":
    raise SystemExit(main())
