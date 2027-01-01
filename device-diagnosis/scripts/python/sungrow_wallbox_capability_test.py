#!/usr/bin/env python3
# /// script
# requires-python = ">=3.13"
# dependencies = [
#     "sungrow-modbus==1.2.0b3",
#     "modbus-connection[tmodbus]==4.12.7",
# ]
# ///
"""Measure a Sungrow wallbox's output current scale, and put everything back.

**It writes to your wallbox.** The wallbox is read only everywhere else in this
project, because three sources disagree on the output current setting (holding
21203: 0.1 A per count here, 0.01 A in discussion #571), which is a factor of
ten on a mains charger. This settles it by the same method the inverter's
capability test uses, and writes nothing until you say so.

Start without `--leave`. That is a dry run: it identifies the wallbox, reads
the rating, the setting and what the car draws, says which scale they fit, and
prints what it would write. With a car charging, "the car draws 13 A while the
setting is 160" already rules out 0.01 A per count, before any write.

**Only on a wallbox no inverter manages.** A wallbox under a hybrid
inverter's energy management (its EV charger settings in iSolarCloud) ignores
writes to its own registers: the inverter drives the output current and
overwrites a write within seconds, and the charge is controlled through the
inverter instead (measured at gerd's). So `--leave` writes nothing unless
`--standalone` says no inverter manages this one.

With `--leave --standalone` it offers 6, 8 and 10 A (60, 80 and 100 counts).
Those are safe at either scale: at the wrong one they offer a tenth.
`--max-amps` lowers the top. It never goes above what you give it, so give it
your installation's limit if that is below 10 A.

    python python/sungrow_wallbox_capability_test.py 192.168.1.60
    python python/sungrow_wallbox_capability_test.py 192.168.1.60 --leave --standalone
    python python/sungrow_wallbox_capability_test.py 192.168.1.60 --restore SNAPSHOT

With a car charging, `--follow` steps the offer from 6 A to your `--max-amps` and
back and times how the car follows; `--above-rating` and
`--fallback` need `--max-amps` given on purpose (the last also needs it no
higher than the setting the wallbox had); `--phase-charging` switches the phase
with the charge stopped first. `--merge-into DIAGNOSIS.json` keeps the run in a
diagnosis document under `wallbox_capability_test`.

**At the wallbox's own address only**: Modbus inside TLS on port 516, unit 248.
Through a WiNet-S the wallbox reads back stale and the readback is not
evidence, so this does not run there.

Before you start:

* **Stop whatever else talks to the wallbox** (Home Assistant, evcc, an
  iHomeManager). It accepts few sessions, refuses connections opened in quick
  succession, and drops a session after sixty seconds of silence.
* **For the behavioural leg, a car must be plugged in and charging.** Without
  one only the raw word is checked, and the run says the scale is not settled.
* **`--enable` and `--below-minimum` write nothing**: a disable ended a
  charge that the enable written back did not resume, and an offer under
  6 A can leave the wallbox suspended (both measured). **`--phase`
  switches the phase setting and back**, and only when nothing is flowing.
  **`--start-stop`** stops and starts the charge once, and only if the
  register reads 0 while a car charges.

The snapshot of what the settings held is written and flushed to the disk
before the first write. If the run dies, `--restore SNAPSHOT` puts it back.
"""

from __future__ import annotations

import argparse
import asyncio
from datetime import UTC, datetime
import json
import logging
from pathlib import Path
import sys
from typing import Any

from modbus_connection import ModbusError
from modbus_connection.tmodbus import ModbusConnection
import probe
import probe_asking
import wallbox_direct

from sungrow_modbus.document_privacy import without_targets
from sungrow_modbus.wallbox import capability_test as wct, ledger

#: Why `--leave` alone writes nothing. Measured at gerd's.
MANAGED = """
Nothing was written. A wallbox managed by an inverter's energy management
(a hybrid inverter's EV charger settings in iSolarCloud) ignores writes to its
own registers: the inverter drives the output current and overwrites a write
within seconds. Its charging is controlled through the inverter instead.
Give --standalone only for a wallbox that no inverter manages.
"""

#: The exit code for a run this script refuses before it connects.
REFUSED_HERE = 2

#: The options passed to `wct.Options` as given, and recorded in the document.
FLAGS = (
    "follow",
    "below_minimum",
    "above_rating",
    "phase_charging",
    "fallback",
)

#: Left in the way a person at a terminal is asked a last time.
CANCELLED = -2

#: The snapshots this process may leave a house described by, for an interrupt.
_SNAPSHOTS: list[Path] = []


#: A wallbox refuses connections opened within seconds of each other, and is
#: fine again after about ten.
RECONNECT_QUIET = 10.0


def _stamp() -> str:
    """Return a sortable timestamp for this run's filenames."""
    return datetime.now(tz=UTC).strftime("%Y%m%d-%H%M%S")


def _workspace() -> Path:
    """Return the directory the run's files belong in: `device-diagnosis/`.

    Anchored on the script, as the inverter's capability test is. Nothing written
    there carries a serial or an address: the report names the model only, and
    the snapshot holds register values. `.gitignore` covers both by name.
    """
    return Path(__file__).resolve().parents[2]


class TlsPort:
    """A wallbox at its own address, as the procedure's `WallboxPort`.

    One session is kept open and reused, because the port refuses quick
    reconnects. A *fresh* read is the one thing that does not reuse it: the
    session is closed, the link is left quiet for ten seconds, and a new one is
    opened, which then serves the reads after it. That is what gives the raw
    readback its independence from the write.
    """

    fresh = True

    def __init__(self, host: str, timeout: float) -> None:
        """Remember where to connect; nothing is opened yet."""
        self.host = host
        self.timeout = timeout
        self._connection: ModbusConnection | None = None

    def _unit(self) -> Any:
        if self._connection is None:
            self._connection = ModbusConnection(
                wallbox_direct.params(self.host), timeout=self.timeout
            )
        return self._connection.for_unit(wallbox_direct.UNIT)

    async def close(self) -> None:
        """Close the session, if one is open."""
        if self._connection is not None:
            await self._connection.close()
            self._connection = None

    async def read(self, space: str, address: int, count: int) -> list[int]:
        """Read on the open session."""
        unit = self._unit()
        if space == "holding":
            return list(await unit.read_holding_registers(address, count))
        return list(await unit.read_input_registers(address, count))

    async def read_fresh(self, space: str, address: int, count: int) -> list[int]:
        """Read on a new session, after ten quiet seconds."""
        await self.close()
        await asyncio.sleep(RECONNECT_QUIET)
        return await self.read(space, address, count)

    async def write(self, address: int, word: int) -> None:
        """Write one holding word."""
        await self._unit().write_register(address, word)


# -- asking and reporting -----------------------------------------------------

#: What each option that writes does, in the words the last question says.
#: `--enable` and `--below-minimum` write nothing: they are recorded as never run.
WRITES: tuple[tuple[str, str], ...] = (
    ("follow", "the output current stepped from 6 A up to {cap:g} A (--follow)"),
    ("above_rating", "an offer of the rating plus 1 A (--above-rating)"),
    ("start_stop", "the charge stopped and started (--start-stop)"),
    ("phase", "the phase switched (--phase)"),
    ("phase_charging", "the phase switched while charging (--phase-charging)"),
    ("fallback", "nothing asked for 75 s, to see it fall back (--fallback)"),
)


def question(args: argparse.Namespace) -> str:
    """Return what this run writes, for the last question: every write named."""
    lines = [
        "",
        "This writes to your wallbox's settings:",
        "  * the output current: 60, 80 and 100 counts, which is 6, 8 and 10 A at",
        "    the reading this project holds and a tenth of that at the other;",
    ]
    lines += [
        f"  * {text.format(cap=args.max_amps)};"
        for name, text in WRITES
        if getattr(args, name, False)
    ]
    lines += [
        "Each is put back afterwards and read back on a fresh session. A charge in",
        "progress may be interrupted.",
        "",
    ]
    return "\n".join(lines)


def _ready(args: argparse.Namespace) -> bool:
    """Ask a last time, defaulting to no; a Ctrl+C there is a no too.

    A run with nobody at a terminal is a no.
    """
    if args.yes:
        return True
    if not sys.stdin.isatty():
        print("No terminal and no --yes: not writing.", file=sys.stderr)
        return False
    print(question(args), file=sys.stderr)
    try:
        answer = probe_asking.prompt(
            "  Do you permit the test to write to the wallbox? [y/N] "
        )
    except (EOFError, KeyboardInterrupt):
        # Before the first write: the caller's cancel says nothing was written.
        print(file=sys.stderr)
        return False
    return answer.strip().lower() in ("y", "yes")


def report(outcome: wct.Outcome, *, leave: bool) -> str:
    """Return the run as text: what was found first, what is not restored first."""
    lines: list[str] = []
    for row in outcome.not_restored:
        lines.append(
            f"NOT RESTORED: holding {row.address + 1} should hold {row.original} "
            f"({row.detail}). Run --restore with the snapshot."
        )
    meaning = wct.CODES[outcome.code]
    if not leave and outcome.code == 0:
        meaning = wct.DRY_RUN_MEANS
    lines.append(f"exit {outcome.code}: {meaning}")
    c = outcome.conditions
    if c.get("model"):
        lines.append(
            f"model {c['model']}, rated {c.get('rated_a')} A, setting word "
            f"{c.get('setting_word')}, status {c.get('status')}, "
            f"the car draws {c.get('draw_a')} A"
        )
    if c.get("scale_before_writing"):
        lines.append(f"scale, before writing: {c['scale_before_writing']}")
    if c.get("guard"):
        lines.append(f"stopped: {c['guard']}")
    for step in outcome.steps:
        lines.append(f"  {step.name}: {step.verdict} -- {step.detail}")
    for row in outcome.restores:
        state = "put back" if row.restored else "NOT put back"
        lines.append(
            f"  restore holding {row.address + 1}: {state} "
            f"({row.original}, {row.attempts} attempt(s))"
        )
    for sentence in outcome.unestablished:
        lines.append(f"  not established: {sentence}")
    return "\n".join(lines)


def document(outcome: wct.Outcome, args: argparse.Namespace) -> dict[str, Any]:
    """Return the run as a JSON document. No serial and no address.

    A step that failed is recorded in the error's own words, and a reconnect
    that failed names where it went: `without_targets` takes that out.
    """
    return without_targets(
        {
            "document": "wallbox_capability_test",
            "script": "sungrow_wallbox_capability_test.py",
            "read_at": datetime.now(UTC).isoformat(timespec="seconds"),
            "leave": args.leave,
            "transport": "tls",
            "fresh_session": True,
            "options": {
                "max_amps": args.max_amps,
                "cap_explicit": args.cap_explicit,
                "enable": args.enable,
                "phase": args.phase,
                "start_stop": args.start_stop,
                **{name: getattr(args, name, False) for name in FLAGS},
            },
            "code": outcome.code,
            "conditions": {
                k: v for k, v in outcome.conditions.items() if k != "refusals"
            },
            "refusals": {
                str(k): v for k, v in outcome.conditions.get("refusals", {}).items()
            },
            "steps": [step._asdict() for step in outcome.steps],
            "restores": [row._asdict() for row in outcome.restores],
            "unestablished": list(outcome.unestablished),
        }
    )


# -- the modes -------------------------------------------------------------------


def _all_back(runner: wct.WallboxCapabilityTest) -> bool:
    """Whether an interrupted run's restore put back every register it touched."""
    touched = runner.snapshot["touched"]
    return (
        runner.code != 5
        and len(runner.restores) >= len(touched)
        and all(row.restored for row in runner.restores)
    )


async def _restore_mode(port: wct.WallboxPort, path: Path) -> int:
    """Put a saved snapshot back, and say what could not be put back."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        raw = {int(address): int(word) for address, word in data["raw"].items()}
        # A snapshot is saved before the first write, with nothing touched yet:
        # an empty list is a run that wrote nothing, not one that names no
        # register.
        touched = [int(address) for address in data.get("touched", raw)]
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as err:
        print(probe.unreadable_snapshot(path, err), file=sys.stderr)
        return 5
    runner = wct.WallboxCapabilityTest(port, wct.Options())
    runner.snapshot = {
        "raw": raw,
        "touched": touched,
        "charging_at_start": bool(data.get("charging_at_start")),
    }
    # A snapshot given to --restore is the owner's file and is never removed:
    # after an interrupt it is only no longer named as a house left changed.
    with probe.interrupted(lambda: _all_back(runner), _SNAPSHOTS.clear):
        await runner.async_restore()
    bad = [row for row in runner.restores if not row.restored]
    for row in runner.restores:
        print(
            f"  holding {row.address + 1}: "
            f"{'put back' if row.restored else 'NOT put back'} ({row.original})",
            file=sys.stderr,
        )
    return 5 if bad else 0


async def _run(
    args: argparse.Namespace,
    port: wct.WallboxPort | None = None,
    clock: Any = None,
) -> int:
    """Do the whole thing, and return the exit code."""
    port = port or TlsPort(args.host, args.timeout)
    directory = _workspace()
    stamp = _stamp()
    snapshot_path = directory / f"{stamp}-wallbox-snapshot.json"
    _SNAPSHOTS.append(Path(args.restore) if args.restore else snapshot_path)
    try:
        if args.restore:
            return await _restore_mode(port, Path(args.restore))
        if args.leave and not args.standalone:
            # Before the last question: a run that would write nothing is
            # refused before anybody is asked to permit it.
            print(MANAGED, file=sys.stderr)
            return REFUSED_HERE
        if args.leave and not _ready(args):
            print("Cancelled. Nothing was written to the wallbox.", file=sys.stderr)
            return CANCELLED

        async def keep(snapshot: dict[str, Any]) -> None:
            probe.save_file(snapshot_path, json.dumps(snapshot, indent=2))

        options = wct.Options(
            leave=args.leave,
            max_amps=args.max_amps,
            start_stop=args.start_stop,
            enable=args.enable,
            phase=args.phase,
            cap_explicit=args.cap_explicit,
            standalone=args.standalone,
            **{name: bool(getattr(args, name, False)) for name in FLAGS},
        )
        runner = wct.WallboxCapabilityTest(
            port,
            options,
            clock=clock,
            on_snapshot=keep if args.leave else None,
            on_step=lambda label: print(f"  {label}", file=sys.stderr),
        )
        with probe.interrupted(
            lambda: _all_back(runner), lambda: snapshot_path.unlink(missing_ok=True)
        ):
            outcome = await runner.async_run()
    except (ModbusError, TimeoutError, OSError):
        logging.getLogger(__name__).exception("lost the wallbox")
        print("Lost the wallbox before the run started.", file=sys.stderr)
        return 1
    finally:
        close = getattr(port, "close", None)
        if close is not None:
            await close()

    print(report(outcome, leave=args.leave), file=sys.stderr)
    if outcome.conditions.get("model"):
        # Never in the way of the before-state's line and the exit code below.
        try:
            out = probe.save_file(
                directory / f"{stamp}-wallbox-capability-test.json",
                json.dumps(document(outcome, args), indent=2),
            )
        except OSError as err:
            print(f"\n  NOT WRITTEN: the result: {err}", file=sys.stderr)
        else:
            print(f"\n  {out}", file=sys.stderr)
    if outcome.not_restored or outcome.code == 5:
        print(
            f"\n  The before-state: {snapshot_path}\n  --restore takes it.",
            file=sys.stderr,
        )
    elif args.leave:
        snapshot_path.unlink(missing_ok=True)
    # Last: a document that will not take the run must not cost its own file.
    if args.merge_into and outcome.conditions.get("model") and args.leave:
        try:
            merged = _merge(Path(args.merge_into), document(outcome, args), args.host)
        except (OSError, ValueError) as err:
            print(f"\n  NOT merged into {args.merge_into}: {err}", file=sys.stderr)
        else:
            print(f"\n  merged into {merged}", file=sys.stderr)
    return outcome.code


def _merge(target: Path, block: dict[str, Any], host: str) -> Path:
    """Keep the run in a diagnosis document, folded with the runs already there.

    Refuses to write if the block holds the address: a refusal costs a minute,
    and an address in a public document is out for good.
    """
    if probe.names_address(json.dumps(block), host):
        raise ValueError(
            f"refusing to merge: the block contains the address ({target})"
        )
    data = json.loads(target.read_text(encoding="utf-8"))
    kept = list(data.get("wallbox_capability_test", {}).get("run_blocks") or [])
    kept = [run for run in kept if ledger.fold_key(run) == ledger.fold_key(block)]
    kept.append(block)
    folded = ledger.fold(kept)
    options = {
        option: bool(block["options"].get(option))
        for _need, option in ledger.CHECKS.values()
        if option
    }
    data["wallbox_capability_test"] = {
        **ledger.document(folded, options),
        "run_blocks": kept,
    }
    return probe.save_file(target, json.dumps(data, indent=2) + "\n")


class _CapChosen(argparse.Action):
    """Record that `--max-amps` was given, so the default is never taken for consent."""

    def __call__(self, parser, namespace, values, option_string=None):  # type: ignore[no-untyped-def]
        """Store the cap and that it was chosen."""
        setattr(namespace, self.dest, values)
        namespace.cap_explicit = True


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Measure a wallbox's output current scale, with leave."
    )
    parser.add_argument("host", nargs="?", help="the wallbox's own address")
    parser.add_argument(
        "--leave", action="store_true", help="write (default: a dry run)"
    )
    parser.add_argument("--yes", action="store_true", help="answer the last question")
    parser.add_argument(
        "--max-amps",
        type=float,
        action=_CapChosen,
        default=wct.DEFAULT_MAX_AMPS,
        help="the highest current to offer (default %(default)s)",
    )
    parser.add_argument(
        "--standalone",
        action="store_true",
        help="no inverter manages this wallbox (without it, nothing is written)",
    )
    parser.add_argument("--start-stop", action="store_true", help="also stop and start")
    parser.add_argument(
        "--enable",
        action="store_true",
        help="recorded as never run: the charge point is never disabled",
    )
    parser.add_argument("--phase", action="store_true", help="also switch the phase")
    parser.add_argument("--follow", action="store_true", help="step 6 A to the cap")
    parser.add_argument(
        "--below-minimum",
        action="store_true",
        help="recorded as never run: nothing under 6 A",
    )
    parser.add_argument(
        "--above-rating", action="store_true", help="offer the rating plus 1 A"
    )
    parser.add_argument(
        "--phase-charging", action="store_true", help="switch phase while charging"
    )
    parser.add_argument("--fallback", action="store_true", help="fall silent for 75 s")
    parser.add_argument(
        "--merge-into", help="keep the run in this diagnosis document (needs --leave)"
    )
    parser.set_defaults(cap_explicit=False)
    parser.add_argument(
        "--restore", help="put a saved snapshot back, and do nothing else"
    )
    parser.add_argument("--timeout", type=float, default=8.0)
    return parser


def _may_have_written(snapshot: Path) -> bool:
    """Whether a snapshot on disk names a register a write went out to.

    The snapshot is saved before the first write with nothing touched, and a
    register is added before its write goes out. One that cannot be read is
    taken for a run that wrote.
    """
    try:
        data = json.loads(snapshot.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return True
    return not isinstance(data, dict) or bool(data.get("touched", True))


def main(argv: list[str] | None = None) -> int:
    """Parse the arguments and run."""
    probe.use_utf8_console()
    args = _parser().parse_args(argv)
    if not args.host:
        _parser().error("the wallbox's address is required")
    for name in ("restore", "merge_into"):
        if (given := getattr(args, name)) and not Path(given).is_file():
            # Before anything connects: found out later, it would cost a run.
            print(f"--{name.replace('_', '-')}: no such file: {given}", file=sys.stderr)
            return 2
    try:
        code = probe.run(_run(args))
    except KeyboardInterrupt:
        left = [
            path for path in _SNAPSHOTS if path.exists() and _may_have_written(path)
        ]
        if not left:
            print("\nInterrupted. Nothing is left changed.", file=sys.stderr)
            return 1
        print(
            "\nInterrupted. The snapshot is still on disk, so the house may carry "
            "this run's values. Run this again with the same address and\n"
            f"  --restore {probe.quoted(left[-1])}",
            file=sys.stderr,
        )
        return 5
    # Nothing ran: a shell would show the negative code as 254.
    return 1 if code == CANCELLED else code


if __name__ == "__main__":
    sys.exit(main())
