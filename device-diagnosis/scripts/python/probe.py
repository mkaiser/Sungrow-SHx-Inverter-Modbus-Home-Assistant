#!/usr/bin/env python3
"""Find out what a Sungrow installation advertises and answers on a LAN.

Run this on a machine **on the same subnet as the inverter** — not inside the
devcontainer, whose Docker bridge does not carry the LAN's multicast traffic.

It answers three questions that decide how the integration's config flow can
discover devices:

1. Does the WiNet-S dongle advertise itself over mDNS, and under what service
   type and properties? If it does, discovery is free and exact, and no
   address sweep is needed at all.
2. Which hosts on this subnet answer on a Modbus port?
3. Which Modbus unit ids answer behind a given host, and what kind of device
   is each one?

Usage:
    python device-diagnosis/scripts/python/probe.py mdns
    python device-diagnosis/scripts/python/probe.py sweep 192.168.1.0/24 [--port 502]
    python device-diagnosis/scripts/python/probe.py units <host> [--port 502]
    python device-diagnosis/scripts/python/probe.py capabilities <host>
    python device-diagnosis/scripts/python/probe.py dump <host>
"""

from __future__ import annotations

import argparse
import asyncio
from collections.abc import Callable, Coroutine, Iterable, Iterator
import contextlib
from datetime import UTC, datetime
import ipaddress
import json
import logging
import os
from pathlib import Path
import re
import shlex
import signal
import sys
import time
from typing import Any, NamedTuple

from modbus_connection import ModbusError, ModbusExceptionError
from modbus_connection.tmodbus import ModbusConnection
import probe_asking
import probe_link
import probe_reading

from sungrow_modbus import (
    hosts_in,
    label_for as package_label_for,
    network_of,
    publish_document,
)
from sungrow_modbus.addresses import field_address
from sungrow_modbus.battery import PACK_VOLTAGE
from sungrow_modbus.diagnosis import Step, async_capability_diagnosis
from sungrow_modbus.discovery import Identity, async_identify
from sungrow_modbus.document_privacy import ADDRESS_HIDDEN, address_tail, stand_in
from sungrow_modbus.document_probes import UNAVAILABLE
from sungrow_modbus.model import SETTLES_NOTHING
from sungrow_modbus.network_names import async_mdns_services

#: Where every file this folder's tools write goes: `device-diagnosis/`,
#: beside the launchers and not beside the Python implementation, whichever
#: directory they were started from. `.gitignore` covers the names inside a
#: checkout.
HERE = Path(__file__).resolve().parents[2]

#: Unit ids worth trying before any wider scan, with what convention says they
#: are. A device is still identified by what answers, never by its address.
CANDIDATE_UNITS: dict[int, str] = {
    1: "inverter (default)",
    # Measured on two WiNet-S dongles: the SBR answers here, not at 200. The
    # specification says as much -- "the battery communication address will be
    # the WiNet internal forwarding address" -- without saying what it is.
    2: "inverter slave, or an SBR battery via WiNet-S",
    3: "inverter slave, or wallbox via WiNet-S",
    4: "inverter (slave)",
    5: "inverter (slave)",
    200: "SBR battery",
    247: "iHomeManager (port 502 to 504)",
    248: "wallbox on RS485 (reported, not measured)",
}

#: Register to read per device kind, chosen so only that kind answers it.
#: (space, address, count, label). The wallbox is asked its model *name*,
#: never the serial two registers below it, because this command prints what
#: it reads and a transcript is pasted where anyone can see it.
IDENTITY_PROBES = [
    (*field_address("device_type_code"), "inverter device type code"),
    (*field_address("model_name", "wallbox"), "wallbox model name"),
    (*PACK_VOLTAGE, "SBR battery voltage"),
]


def save_file(path: Path, text: str) -> Path:
    """Write a file whole or not at all, on the disk before returning.

    A capability test saves its snapshot again before each write to the house.
    Written in place, a full disk or a power cut would leave an empty file where
    the only record of the house's own settings had been.
    """
    path = path.resolve()
    # The same ending, so the name `.gitignore` covers covers this one too.
    fresh = path.with_name(f".{path.name}")
    try:
        with fresh.open("w", encoding="utf-8") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        fresh.replace(path)
    finally:
        fresh.unlink(missing_ok=True)
    # The new name is on the disk once its folder is. Windows opens no folder.
    with contextlib.suppress(OSError):
        folder = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(folder)
        finally:
            os.close(folder)
    return path


def unreadable_snapshot(path: Path, error: BaseException) -> str:
    """Say that a snapshot given to `--restore` cannot be read; the run exits 5.

    5, not 1: the file was written before a run's first write, so the house
    may carry that run's values, and nothing here can say which.
    """
    return (
        f"\n--restore: {path} cannot be read as a snapshot "
        f"({type(error).__name__}: {error}), so nothing was written and nothing "
        "is known to be back. Keep the file. What the run changed is in its "
        "report, under what it wrote; set those back by hand, in the device's "
        "own app or on its display."
    )


def names_address(text: str, host: str) -> bool:
    """Whether a text to publish holds the address a device was reached at.

    Not a bare name such as `inverter`, which is a word every block uses and
    places no house.
    """
    return ("." in host or ":" in host) and host in text


async def cmd_mdns(args: argparse.Namespace) -> int:
    """Render the package's optional mDNS discovery result for a user."""
    try:
        found = await async_mdns_services(args.seconds)
    except RuntimeError:
        print(
            "mDNS discovery needs the optional sungrow-modbus discovery extra.\n\n"
            "  Install it: pip install sungrow-modbus[discovery]\n"
            "  Sweep the network instead: "
            f"python {_script_name()} sweep 192.168.1.0/24"
        )
        return 1
    if not found:
        print(
            "Nothing advertised. Either nothing is on this segment, or "
            "multicast is not reaching this host. Run a network sweep on "
            "the LAN itself."
        )
        return 1
    for name, entry in sorted(found.items()):
        interesting = "sungrow" in (name + str(entry)).lower()
        mark = "  <-- SUNGROW" if interesting else ""
        print(f"\n{name}{mark}")
        print(f"  type      {entry['type']}")
        addresses = ", ".join(str(address) for address in entry["addresses"])
        print(f"  addresses {addresses}:{entry['port']}")
        for key, value in entry["properties"].items():
            print(f"  {key:<12}{value}")
    return 0


async def cmd_sweep(args: argparse.Namespace) -> int:
    """Check every address in a subnet for an open Modbus port."""
    net = ipaddress.ip_network(args.subnet, strict=False)
    hosts = list(net.hosts())
    if len(hosts) > args.max_hosts:
        print(
            f"{net} holds {len(hosts)} addresses, over the --max-hosts limit of "
            f"{args.max_hosts}. A /24 sweeps in a few seconds; a /16 takes "
            f"minutes and floods the segment with ARP. Narrow it, or raise the "
            f"limit deliberately.",
            file=sys.stderr,
        )
        return 2

    sem = asyncio.Semaphore(args.concurrency)

    async def check(ip):
        async with sem:
            if await probe_link._tcp_open(str(ip), args.port, args.timeout):
                return str(ip)
            return None

    # One rewriting line rather than a percentage printed every 10%, which
    # is both less informative than a bar and clutter in a redirected log.
    bar = probe_reading._Progress(f"probing {net}", len(hosts))
    hits = 0

    async def counted(ip):
        nonlocal hits
        result = await check(ip)
        if result:
            hits += 1
        bar.step(f"{hits} open" if hits else "")
        return result

    print(f"Sweeping {len(hosts)} addresses in {net} on port {args.port}...")
    print(
        f"{args.concurrency} at a time, {args.timeout:g}s timeout. Over a VPN, "
        f"lower the concurrency and raise the timeout: 512 connections at once "
        f"through a tunnel queue behind each other, and a host that answers in "
        f"200ms gets reported closed.",
        flush=True,
    )
    t0 = time.perf_counter()
    results = await asyncio.gather(*(counted(ip) for ip in hosts))
    elapsed = time.perf_counter() - t0
    bar.finish()
    live = [ip for ip in results if ip]
    print(
        f"{len(live)} answered in {elapsed:.1f}s ({len(hosts) / elapsed:.0f} probes/s)"
    )
    for ip in live:
        print(f"  {ip}:{args.port}")
    return 0 if live else 1


async def cmd_units(args: argparse.Namespace) -> int:
    """Ask each candidate unit id what it is, using the device library."""
    total = len(CANDIDATE_UNITS) * len(IDENTITY_PROBES)
    print(f"Probing {args.host}:{args.port} for devices.")
    print(
        f"{len(CANDIDATE_UNITS)} unit ids x {len(IDENTITY_PROBES)} probes = {total} "
        f"reads, up to {args.retries} attempts each at a {args.timeout:.0f}s timeout. "
        f"Worst case {total * args.retries * args.timeout / 60:.0f} min if nothing "
        f"answers at all.\n"
    )
    # One connection for every probe: these units share a link in the real
    # integration too, and opening one per probe is what overwhelms a WiNet-S.
    connection = ModbusConnection(
        probe_link.link_params(args.host, args.port), timeout=args.timeout
    )
    answered = 0
    try:
        for index, (unit_id, convention) in enumerate(CANDIDATE_UNITS.items(), 1):
            print(
                f"[{index}/{len(CANDIDATE_UNITS)}] unit {unit_id} -- {convention}",
                flush=True,
            )
            unit = connection.for_unit(unit_id)
            kinds = []
            lost = 0
            for space, address, count, label in IDENTITY_PROBES:
                # Retried, because a device that accepts one Modbus session at
                # a time drops this one whenever something else is polling it,
                # and a single timeout would be published as "no such device".
                # A refusal is an answer and is not retried: asked again, it
                # could end as a timeout and print as silence.
                values, error = None, None
                try:
                    values = await probe_link._async_read_retrying(
                        probe_link._reader(unit, space), address, count, args.retries
                    )
                except (ModbusError, TimeoutError, OSError) as err:
                    error = err
                # Every outcome is printed, not just the useful ones: a silent
                # unit and a unit that refused the address are different
                # facts, and only saying "ANSWERED" would hide the difference.
                if values is None:
                    print(f"      {label:<32} -- {type(error).__name__}")
                    # A refusal is the unit answering; anything else is not,
                    # a busy dongle's answer included.
                    lost += not isinstance(error, ModbusExceptionError) or isinstance(
                        error, SETTLES_NOTHING
                    )
                elif any(v not in (0, 0xFFFF) for v in values):
                    print(f"      {label:<32} == {values}")
                    kinds.append(f"{label}={values}")
                else:
                    print(f"      {label:<32} -- answered, but empty: {values}")
            if kinds:
                answered += 1
                print(f"  --> unit {unit_id} IS A DEVICE: {'; '.join(kinds)}\n")
            elif lost == len(IDENTITY_PROBES):
                # Every probe lost on the link: no answer, not "nothing here".
                print(f"  --> unit {unit_id}: no answer (the link)\n")
            else:
                print(f"  --> unit {unit_id}: nothing here\n")
    finally:
        await connection.close()
    print(f"{answered} of {len(CANDIDATE_UNITS)} candidate unit ids answered.")
    return 0


class Reading(NamedTuple):
    """Everything one pass over a device produced, for a caller to summarise.

    Returned whole so that nothing reporting on a run has to read the
    registers again. The summary in `sungrow_diagnosis.py` renders from `document`
    specifically: every claim it makes is then a value that was actually
    published, rather than a third source of truth that could drift from both.
    """

    document: dict
    written: list[Path]
    missing: list[str]


#: This script's own path, as a diagnosis records it. One constant because
#: it is written into every document and asserted in the tests.
SCRIPT = "python/probe.py"


def _run_command(script: str) -> str:
    """Return a command for a sibling script that will actually work.

    Relative to the working directory when the script is underneath it, never
    an absolute path that is only this machine's; and `python3`, which is the
    name that exists everywhere this runs, where `python` is often missing and
    the script's executable bit cannot be relied on.
    """
    here = Path(__file__).resolve().parent / script
    try:
        shown = here.relative_to(Path.cwd())
    except ValueError:
        shown = here
    return f"python3 {shown}"


#: An argument no shell reads anything into, on either system.
_PLAIN_ARGUMENT = re.compile(r"[\w.:/\\@+=,-]+")


def launcher() -> str:
    """Return the launcher the way it is typed on this system."""
    return "diagnosis.cmd" if os.name == "nt" else "./diagnosis.sh"


def quoted(value: object) -> str:
    """Quote one argument of a printed command for this system's shell.

    A command is printed to be pasted back. `shlex` quotes for a POSIX shell,
    and `cmd.exe` takes its single quotes as part of the argument: a path with
    a space in it then names two files that are not there. On Windows this
    follows the C runtime's rules instead, which is what splits the line for
    Python there: double quotes, a quote inside escaped with a backslash, and
    the backslashes before either doubled.
    """
    text = str(value)
    if os.name != "nt":
        return shlex.quote(text)
    if _PLAIN_ARGUMENT.fullmatch(text):
        return text
    inner = re.sub(r'(\\*)"', lambda found: found.group(1) * 2 + '\\"', text)
    inner = re.sub(r"(\\+)$", lambda found: found.group(1) * 2, inner)
    return f'"{inner}"'


def joined(parts: Iterable[object]) -> str:
    """Return `parts` as one command line, each argument quoted for this shell."""
    return " ".join(quoted(part) for part in parts)


def _script_name() -> str:
    """Return this script the way the person running it would type it.

    `command_line` exists so a reading can be repeated, so it has to name the
    path that actually works where the reading was taken. Inside the checkout
    that is the repository path; in a downloaded copy of the folder there is
    no `scripts/` directory above it and the command is `python probe.py`. Printing the
    repository path there would be an instruction that fails.
    """
    here = Path(__file__).resolve()
    if here.parent.name == "python":
        return SCRIPT
    return here.name


#: Flags that shape what was collected, in the order they read best. `--save`
#: and `--label` are left out on purpose: they are local paths and a filename,
#: and they say nothing about the reading.
INVOCATION_FLAGS = (
    ("--port", "port"),
    ("--unit", "unit"),
    ("--timeout", "timeout"),
    ("--passes", "passes"),
    ("--transport", "transport"),
    ("--proxy", "proxy"),
    ("--reporter", "reporter"),
    ("--battery", "battery"),
    ("--comment", "comment"),
    ("--other-inverter", "other_inverter"),
    ("--other-inverter-detail", "other_inverter_detail"),
)


def _invocation(args: object | None) -> str:
    """Return the command that would reproduce this reading.

    Rebuilt from the parsed arguments rather than copied from `sys.argv`, for
    a reason that matters more than tidiness: most of these documents are
    collected by answering prompts, where there is no command line at all.
    Reconstructing it means an interactive session still publishes something
    somebody can run -- their own reading, repeated, or a contributor's setup
    reproduced on request.

    **The host is masked.** Of a LAN address the first two octets are
    replaced with `***.***` and the tail remains, so a contributor can
    identify the route to reuse; any other host is a placeholder. Values are
    shell-quoted, so a comment with spaces or an apostrophe pastes back intact.
    """
    script = _script_name()
    if args is None:
        return f"{script} capabilities <host>"

    host = str(getattr(args, "host", ""))
    tail = address_tail(host)
    shown_host = "<host>" if tail == ADDRESS_HIDDEN else f"***.***.{tail}"
    parts = [script, "capabilities", shown_host]
    for flag, attribute in INVOCATION_FLAGS:
        value = getattr(args, attribute, None)
        if value is None or value == "":
            continue
        if isinstance(value, float):
            value = f"{value:g}"
        parts += [flag, quoted(value)]
    if getattr(args, "dump", False):
        parts.append("--dump")
    return " ".join(parts)


def _document(raw: dict, probed: dict) -> dict:
    """Build the publishable document through the shared package API."""
    claimed = raw.get("connection", {})
    return publish_document(
        raw,
        probed,
        command_line=raw.get("command_line", f"{SCRIPT} capabilities <host>"),
        host=str(raw.get("host", "")),
        user_inputs={
            "reporter": raw.get("reporter", "anonymous"),
            "comment": raw.get("comment", ""),
            "battery": raw.get("battery", ""),
            "transport": claimed.get("reported_by_hand", ""),
            "modbus_proxy": raw.get("proxy", ""),
            "other_inverter": raw.get("other_inverter", ""),
            "other_inverter_detail": raw.get("other_inverter_detail", ""),
        },
        serial=str(raw.get("serial", "")),
    )


def _sorted_deep(value: object) -> object:
    """Return the value with every mapping key-sorted, recursively."""
    if isinstance(value, dict):
        return {key: _sorted_deep(value[key]) for key in sorted(value)}
    if isinstance(value, list):
        return [_sorted_deep(item) for item in value]
    return value


def _ordered(document: dict) -> dict:
    """Return the document with its top-level order kept and the rest sorted.

    `sort_keys=True` was doing both jobs and only one of them well. Sorting
    matters *inside* the document, where the keys are register labels and
    field names: a stable order is what makes two diagnoses diffable and
    keeps a re-read from churning the whole file. At the top level it is
    actively wrong, because those keys are not a list of anything -- they are
    a document with a beginning, and alphabetical order opened every file with
    22 register probes and buried what setup it was underneath them.
    """
    return {key: _sorted_deep(value) for key, value in document.items()}


def _destination(directory: Path, label: str, raw: dict, document: dict) -> Path:
    """Return where to write, and never over another device's document.

    Two readings of one machine can derive the same name: same serial, same
    battery, same capabilities, and the only thing between them is the path
    they came through -- which the label spells out only when somebody *said*
    which path it was. Answer "not sure" twice, as a first-time contributor
    reasonably does, and the second reading lands on the first one's filename.
    That has already cost a file in this project.

    Same device re-read still overwrites, because that is a correction and a
    directory of `-2`, `-3` copies of one machine is worse than none. The two
    cases are told apart by the **address tail** both documents carry. Where
    neither was read at a LAN address, both say `xxx.xxx` and nothing published can tell
    them apart, so the reading is treated as another device: a spurious
    second file costs a filename, and being wrong the other way costs a
    reading.
    """
    tail = str(document.get("ip_address_last_two_octets") or "")
    known = bool(tail) and tail != ADDRESS_HIDDEN

    def is_this_device(stem: str) -> bool:
        """Whether the document called `stem` came from this same address."""
        if not known:
            return False
        try:
            theirs = json.loads(
                (directory / f"{stem}.json").read_text(encoding="utf-8")
            )
        except (OSError, ValueError):
            return False
        return theirs.get("ip_address_last_two_octets") == tail

    candidates = [label]
    if known:
        # The address tail, which is in the document precisely so that several
        # readings from one house can be told apart.
        candidates.append(f"{label}-{tail.replace('.', '-')}")
    candidates += [f"{label}-{number}" for number in range(2, 20)]

    for stem in candidates:
        path = directory / f"{stem}.json"
        if not path.exists() or is_this_device(stem):
            if stem != label:
                print(
                    f"\n  {label}.json is already here from another reading, so"
                    f"\n  this one is written as {path.name} rather than"
                    "\n  over the top of it."
                )
            return path
    # Twenty readings of one label is not a case worth coding for; overwriting
    # the first is still wrong, so the timestamp goes in the name.
    return directory / f"{label}-{str(raw.get('read_at', '')).replace(':', '')}.json"


def _save(directory: Path, label: str, raw: dict, probed: dict) -> list[Path]:
    """Write the one publishable document, and nothing else.

    The reading in memory carries the real serial and the full address; the
    document carries a stand-in serial and, with permission, two octets. No
    un-redacted copy is written: the transcript beside it already holds what
    the document leaves out, so a second private file would only be one more
    thing to forward by mistake.
    """
    directory.mkdir(parents=True, exist_ok=True)
    document = _ordered(_document(raw, probed))
    path = _destination(directory, label, raw, document)
    path.write_text(json.dumps(document, indent=2) + "\n")
    return [path]


#: What a terminal says when the link loses a step, on the step's own line.
_LOST = {
    Step.READINGS: ("decoded readings", "NONE READ ({error})"),
    Step.REGISTER_DUMP: (
        "register dump",
        "stopped early ({error}); the document is written without it",
    ),
    Step.BATTERY: ("battery readings", "failed ({error})"),
    Step.WALLBOX: ("wallbox dump", "stopped early ({error})"),
    Step.METER: ("meter dump", "stopped early ({error})"),
}


def _lost(step: Step, error: BaseException) -> None:
    """Say which step the link lost; the diagnosis carries on without it."""
    label, text = _LOST.get(step, (str(step), "failed ({error})"))
    print(f"  {label:<38}{text.format(error=type(error).__name__)}")


async def capabilities(args: argparse.Namespace) -> Reading:
    """Print one device's capability diagnosis, for comparing setups."""
    conn = ModbusConnection(
        probe_link.link_params(args.host, args.port), timeout=args.timeout
    )
    raw: dict[str, object] = {
        "host": args.host,
        "port": args.port,
        "unit": args.unit,
        "read_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "reporter": args.reporter,
        "battery": args.battery,
        "comment": args.comment,
        "proxy": args.proxy,
        # `getattr`, because the bare `capabilities` subcommand's parser
        # supplies these and older callers holding a hand-built Namespace do
        # not. Absent reads the same as unasked, which is the honest default.
        "other_inverter": getattr(args, "other_inverter", ""),
        "other_inverter_detail": getattr(args, "other_inverter_detail", ""),
        # Reconstructed here rather than stored as the Namespace it came
        # from: `raw` is written out as JSON, and an argparse Namespace is not
        # serialisable -- which would have failed at the last line of a run
        # that had already spent a minute reading the device.
        #
        # `sungrow_diagnosis.py` hands its own line, which repeats the whole
        # diagnosis -- block read test included -- without a question.
        "command_line": getattr(args, "command_line", None) or _invocation(args),
        # What the block read test found, when the caller ran one and handed
        # it over. `sungrow_diagnosis.py` does; the bare `capabilities` subcommand does
        # not, and a document without it says so by its absence rather than
        # by an empty section.
        "block_read_test": getattr(args, "block_read_test", None),
        # What the device says about itself beside Modbus, when the caller
        # browsed for it: `sungrow_diagnosis.py` does, once per run.
        "network_names": getattr(args, "network_names", None),
        "registers": {},
    }
    probed: dict[str, object] = {
        "read_at": raw["read_at"],
        "registers": {},
    }
    print(f"{args.host}:{args.port} unit {args.unit}")
    try:
        diagnosis = await async_capability_diagnosis(
            probe_reading._TerminalSource(conn, args, probed), on_failure=_lost
        )
    finally:
        await conn.close()

    if diagnosis.serial is not None:
        raw["serial"] = diagnosis.serial
    raw["firmware"] = diagnosis.firmware
    if diagnosis.readings is not None:
        raw["readings"] = diagnosis.readings
    if diagnosis.register_dump is not None:
        raw["register_dump"] = diagnosis.register_dump
    if diagnosis.read_framing is not None:
        raw["read_framing"] = diagnosis.read_framing
    raw["connection"] = probe_link.with_link_drops(diagnosis.connection)
    raw["registers"] = diagnosis.probe_values
    probed["registers"] = diagnosis.probe_states
    if diagnosis.battery_pack is not None:
        raw["battery_pack"] = diagnosis.battery_pack
    if diagnosis.wallbox is not None:
        raw["wallbox"] = diagnosis.wallbox
    if diagnosis.meter is not None:
        raw["meter"] = diagnosis.meter
    if diagnosis.failed:
        raw["steps_lost"] = dict(diagnosis.failed)

    # Computed whether or not anything is saved, because a caller wanting to
    # summarise the run needs to know the reading was thin.
    missing = diagnosis.thin()
    if missing and args.save:
        print(
            f"\n  WARNING: {', '.join(missing)} did not read, so the "
            f"filename below is missing what it would have said.\n"
            f"  Both answer on a quiet inverter -- worth re-running.",
        )
    document = _document(raw, probed)
    written: list[Path] = []
    if args.save:
        label = args.label or package_label_for(document)
        written = list(_save(Path(args.save), label, raw, probed))
        for path in written:
            print(f"  wrote {path}")
    return Reading(document, written, missing)


async def cmd_capabilities(args: argparse.Namespace) -> int:
    """Diagnose one device, as the `capabilities` subcommand."""
    if args.save is None:
        args.save = str(Path.cwd())
    reading = await capabilities(args)
    for path in reading.written:
        try:
            display_path = path.relative_to(Path.cwd())
        except ValueError:
            display_path = path
        merge = [
            "python/sungrow_capability_test.py",
            args.host,
            "--port",
            str(args.port),
            "--unit",
            str(args.unit),
            "--merge-into",
            str(display_path),
        ]
        print(f"\nDiagnosis complete; document written to: {display_path}")
        print("To add the capability-test result, run:")
        print("  " + joined(merge))
    return 0


async def cmd_dump(args: argparse.Namespace) -> int:
    """Read a raw register range, block by block, and record what answered.

    The diagnosis checks registers we already know about. This is for the
    ones we do not: the wallbox's undecoded addresses between its mapped
    fields, or any range a new model might answer. A block that fails is
    retried one register at a time, so one bad address does not hide the
    fifteen good ones beside it. An address the device refused and one that
    got no answer are kept apart: a timeout says nothing about the register.
    """
    conn = ModbusConnection(
        probe_link.link_params(args.host, args.port), timeout=args.timeout
    )
    unit = conn.for_unit(args.unit)
    read = (
        unit.read_input_registers
        if args.space == "input"
        else unit.read_holding_registers
    )
    found: dict[int, int] = {}
    unavailable: list[int] = []
    refused: list[int] = []
    no_answer: list[int] = []

    print(
        f"{args.host}:{args.port} unit {args.unit}, {args.space} "
        f"{args.start}-{args.start + args.count - 1} (protocol addresses)"
    )
    try:
        for block_start in range(args.start, args.start + args.count, args.block):
            size = min(args.block, args.start + args.count - block_start)
            try:
                values = list(await read(block_start, size))
            except (ModbusError, TimeoutError, OSError):
                values = None
            if values is None:
                for address in range(block_start, block_start + size):
                    try:
                        single = list(await read(address, 1))
                    except ModbusExceptionError as err:
                        busy = isinstance(err, SETTLES_NOTHING)
                        (no_answer if busy else refused).append(address)
                        continue
                    except (ModbusError, TimeoutError, OSError):
                        no_answer.append(address)
                        continue
                    if single[0] in UNAVAILABLE:
                        unavailable.append(address)
                    else:
                        found[address] = single[0]
                continue
            for offset, value in enumerate(values):
                address = block_start + offset
                if value in UNAVAILABLE:
                    unavailable.append(address)
                else:
                    found[address] = value
    finally:
        await conn.close()

    for address, value in sorted(found.items()):
        print(f"  {address:<8}(reg {address + 1:<8}) 0x{value:04X}  {value}")
    print(
        f"  {len(found)} answered, {len(unavailable)} unavailable, "
        f"{len(refused)} refused, {len(no_answer)} without an answer"
    )

    if args.save:
        directory = Path(args.save)
        directory.mkdir(parents=True, exist_ok=True)
        label = args.label or f"{args.host.replace('.', '_')}-{args.space}-{args.start}"
        path = directory / f"{label}.dump.json"
        path.write_text(
            json.dumps(
                {
                    "host": args.host,
                    "port": args.port,
                    "unit": args.unit,
                    "space": args.space,
                    "read_at": datetime.now(UTC).isoformat(timespec="seconds"),
                    "values": {str(a): v for a, v in sorted(found.items())},
                    "unavailable": sorted(unavailable),
                    "refused": sorted(refused),
                    "no_answer": sorted(no_answer),
                },
                indent=2,
            )
            + "\n"
        )
        print(f"  wrote {path}")
    return 0


async def identify(host: str, port: int) -> Identity:
    """Identify an endpoint through the reusable package implementation."""
    return await async_identify(
        host,
        port,
        connection_factory=probe_link.open_link,
    )


def described(who: Identity) -> str:
    """Return the one-line description a menu shows.

    The serial is printed with its stand-in beside it, because that is the
    name the published file will carry; the wording matches the document's own
    `serial_anonymized_hashed`.
    """
    if who.error is not None:
        return who.error
    if who.kind == "ihomemanager":
        # No serial line: the iHM's identity block has none, and nothing here
        # goes looking for one. The unit is always worth printing for this
        # device, because 247 is the whole reason it was found.
        model = who.model or "iHomeManager"
        return f"{model} -- on unit {who.unit}, port answered as an energy manager"
    if who.kind == "logger":
        return f"{who.model} -- on unit {who.unit}, a Sungrow Logger"
    if who.kind == "micro_inverter":
        return (
            f"{who.model}, serial {who.serial}, anonymized to {stand_in(who.serial)}"
            " -- a microinverter, read raw by its own package"
            if who.serial
            else f"{who.model} -- a microinverter that reported no serial"
        )
    if who.kind == "unit247":
        # Neither the iHomeManager's type code nor a known Logger's.
        return f"{who.model} -- neither an iHomeManager nor a known Logger"
    described = f"serial {who.serial}, anonymized to {stand_in(who.serial)}"
    if who.kind == "string_inverter":
        described += " -- a string inverter, read by its own map"
    if who.device_type_code is not None:
        model = who.model or f"0x{who.device_type_code:04X}"
        described = f"{model}, {described}"
    # Said only when it is not the obvious one, because on every other
    # address this line is already dense and unit 1 carries no information.
    if who.unit is not None and who.unit != 1:
        described += f" -- on unit {who.unit}, not 1"
    return described


async def _sweep_addresses(network: str, port: int) -> tuple[list[str], float]:
    """Return the addresses with that port open, and how long the sweep took.

    The duration is reported because it is the one number that says whether
    to trust a negative result. A /24 back in a second was swept at LAN
    speed; the same /24 taking half a minute went through a tunnel, and a
    tunnelled sweep that finds nothing is worth repeating before believing.
    """
    try:
        hosts = hosts_in(network)
    except ValueError as error:
        print(f"  {network} is not a network this can sweep: {error}")
        return [], 0.0
    # Deliberately gentler than the `sweep` command's defaults: this path is
    # for somebody who does not know the answers yet, quite possibly over a
    # VPN, and a false negative here sends them looking in the wrong place.
    semaphore = asyncio.Semaphore(32)
    # The bar matters most on exactly this path. Every address with nothing
    # listening costs the full timeout, so a quiet network is the slowest
    # case and the one where somebody wonders whether it has hung -- and this
    # sweep is deliberately gentle, 32 at a time with a 4 second timeout.
    bar = probe_reading._Progress(f"sweeping {network}", len(hosts))
    hits = 0

    async def check(host: str) -> str | None:
        nonlocal hits
        async with semaphore:
            found_here = await probe_link._tcp_open(host, port, 4.0)
        if found_here:
            hits += 1
        bar.step(f"{hits} found" if hits else "")
        return host if found_here else None

    started = time.perf_counter()
    found = [h for h in await asyncio.gather(*(check(h) for h in hosts)) if h]
    bar.finish(f"{len(found)} of {len(hosts)} answered")
    return found, time.perf_counter() - started


def _default_network() -> str:
    """Guess a network worth offering, and never offer the Docker bridge.

    In the devcontainer the only local address is on 172.17.0.0/16, which is
    the bridge and never where an inverter is. Offering it would be worse
    than offering nothing, so a private-looking address that is not the
    bridge is used and otherwise a common home range is suggested.
    """
    try:
        import socket

        probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        probe.connect(("192.168.1.1", 1))
        address = probe.getsockname()[0]
        probe.close()
        if not address.startswith("172.17."):
            # A /24, which is what a home router hands out. The prefix is not
            # knowable from a socket, and a wrong guess only changes the
            # default offered, which the person can type over.
            return network_of(address, 24)
    except (OSError, ValueError):
        pass
    return "192.168.178.0/24"


def _ignore_resets(loop: asyncio.AbstractEventLoop, context: dict) -> None:
    """Keep a device's connection reset off the terminal, and nothing else.

    On Windows the Proactor loop reports a socket the peer reset while it was
    being closed -- `ConnectionResetError [WinError 10054]` -- through the
    loop's exception handler, as a traceback. A Sungrow resets sessions it
    no longer wants, and identification opens several, so a run printed one
    that changed nothing and read as a failure. The reset reached no code of
    ours: every read that mattered had already answered or raised.
    """
    if isinstance(context.get("exception"), ConnectionResetError):
        logging.getLogger(__name__).debug(
            "connection reset by the device: %s", context.get("message")
        )
        return
    loop.default_exception_handler(context)


#: What every Ctrl+C after the first prints, and nothing else happens.
RESTORING = b"\nrestoring, please wait\n"


def run[T](main: Coroutine[Any, Any, T]) -> T:
    """`asyncio.run`, with Ctrl+C that cannot cut a restore short.

    `asyncio.run` cancels the main task on the first Ctrl+C, which a restore's
    shield absorbs, and raises `KeyboardInterrupt` inside the loop on the
    second, which nothing absorbs: a restore was skipped half done from a
    terminal. Here the first Ctrl+C cancels the run once and every later one
    only says that a restore is going on. Ends in `KeyboardInterrupt` once the
    cancelled run is through, as before.

    A plain `signal.signal` handler, not `loop.add_signal_handler`: the
    diagnosis runs on Windows too, where asyncio has none. A kill from outside
    is not caught: the snapshot stays for `--restore`.

    Also keeps a device's connection resets quiet.
    """

    async def guarded() -> T:
        loop = asyncio.get_running_loop()
        loop.set_exception_handler(_ignore_resets)
        task = asyncio.current_task()
        assert task is not None
        asked = False

        def on_interrupt(_signum: int, _frame: Any) -> None:
            nonlocal asked
            if asked:
                # Not print(): a handler may run inside a print of the run's.
                with contextlib.suppress(OSError):
                    os.write(2, RESTORING)
                return
            asked = True
            loop.call_soon_threadsafe(task.cancel)

        previous = signal.signal(signal.SIGINT, on_interrupt)
        try:
            return await main
        finally:
            signal.signal(signal.SIGINT, previous)

    try:
        return asyncio.run(guarded())
    except asyncio.CancelledError:
        raise KeyboardInterrupt from None


@contextlib.contextmanager
def interrupted(
    put_back: Callable[[], bool], settle: Callable[[], object]
) -> Iterator[None]:
    """Let a finished restore, not the Ctrl+C, decide what an interrupted run left.

    Around the await of a run or a restore. A Ctrl+C cancels it once (`run`),
    the restore behind its shield runs to its end, and the cancellation then
    arrives here with the result that would have been returned thrown away.
    Where `put_back()` says everything went back, `settle()` removes the
    snapshot or stops naming it, so the interrupt does not end in exit 5 and
    an instruction to restore what is already back.
    """
    try:
        yield
    except asyncio.CancelledError:
        if put_back():
            settle()
        raise


def use_utf8_console() -> None:
    """Make this process's console encode anything, so printing cannot fail.

    Rendering must never be able to fail on data already read.

    A device name, an mDNS TXT value or a register dump can hold bytes that
    are not text, which the library renders as U+FFFD (it decodes with
    `errors="replace"`). A legacy Windows console codepage has no mapping for
    U+FFFD, so `print` raises `UnicodeEncodeError` **part way through the
    listing** -- measured on Windows PowerShell 5.1, where a Thread border
    router's binary `_meshcop` record killed the browse.

    That is worse than it sounds. `cmd_mdns` prints sorted by instance name,
    so what is lost is everything sorting after the offender -- `SUNGROW*`
    and `WiNet-WebServer` among them. The reader sees a short list with no
    Sungrow in it, the traceback on stderr where a scrollback hides it, and
    no reason to doubt the result: exactly the false negative that
    `mdns.services_heard` exists to prevent.

    Forcing UTF-8 on a cp1252 console renders those few binary fields as
    mojibake. Mojibake in a field nobody can read anyway is the right price
    for never losing a record.

    Every entry point in this folder calls this first, from one place so the
    reasoning cannot drift between copies, and **before** anything replaces
    `sys.stdout` -- `sungrow_diagnosis.run` wraps it in a `Tee`, which has no
    `reconfigure` and whose console write is the one write it does not guard.
    Idempotent, so a launcher that dispatches into another entry point may
    call it twice.
    """
    for stream in (sys.stdout, sys.stderr):
        with contextlib.suppress(AttributeError, OSError, ValueError):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")


def main() -> int:
    """Parse arguments and run the requested probe."""
    use_utf8_console()

    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = parser.add_subparsers(dest="command", required=False)

    p_mdns = sub.add_parser("mdns", help="see what the LAN advertises over mDNS")
    p_mdns.add_argument("--seconds", type=float, default=8.0)
    p_mdns.set_defaults(func=cmd_mdns)

    p_sweep = sub.add_parser(
        "sweep",
        help="find hosts with a Modbus port open",
        # The example goes in the **metavar**, so it appears in the usage line
        # argparse prints when the argument is missing -- which is the moment
        # somebody needs it. `help=` is only shown by `--help`, which is not
        # what you are looking at when you have just been told an argument is
        # required.
        epilog=(
            "examples:\n"
            "  probe.py sweep 192.168.1.0/24            a home network\n"
            "  probe.py sweep 192.168.1.0/24 --port 503 a Logger, or an\n"
            "                                           iHomeManager at unit 247\n"
            "  probe.py sweep 192.168.1.0/24 --port 516 Modbus inside TLS: a\n"
            "                                           WiNet-S, or a wallbox at\n"
            "                                           its own address. Found\n"
            "                                           here; sungrow_diagnosis.py\n"
            "                                           reads a wallbox\n"
            "  probe.py sweep 10.0.0.0/24 --concurrency 32 --timeout 3\n"
            "                                           through a VPN: fewer at\n"
            "                                           once, and more patience\n\n"
            "Or run sungrow_diagnosis.py, which asks for the network and offers yours"
            " as\n"
            "the default."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p_sweep.add_argument(
        "subnet",
        metavar="192.168.1.0/24",
        help="the network to sweep, in CIDR form",
    )
    p_sweep.add_argument("--port", type=int, default=502)
    # Past one second, when TCP sends a lost first packet again.
    p_sweep.add_argument("--timeout", type=float, default=2.5)
    p_sweep.add_argument("--concurrency", type=int, default=512)
    p_sweep.add_argument("--max-hosts", type=int, default=4096)
    p_sweep.set_defaults(func=cmd_sweep)

    p_units = sub.add_parser("units", help="find Modbus units behind one host")
    p_units.add_argument("host")
    p_units.add_argument("--port", type=int, default=502)
    p_units.add_argument("--timeout", type=float, default=3.0)
    p_units.add_argument(
        "--retries",
        type=int,
        default=3,
        help="attempts per read (default 3). A Sungrow accepts very few "
        "Modbus sessions, so one timeout is not evidence of absence",
    )
    p_units.set_defaults(func=cmd_units)

    p_caps = sub.add_parser(
        "capabilities", help="diagnose one device, for comparing test setups"
    )
    p_caps.add_argument("host")
    p_caps.add_argument("--port", type=int, default=502)
    p_caps.add_argument("--unit", type=int, default=1)
    p_caps.add_argument("--timeout", type=float, default=5.0)
    p_caps.add_argument(
        "--save",
        nargs="?",
        const=str(HERE),
        help="write <label>.json here, the publishable document "
        "(default: device-diagnosis/)",
    )
    p_caps.add_argument(
        "--label",
        help="name the file this. The default is derived from what the device "
        "said -- model, phases, what is attached -- and never from the serial "
        "or the host, which are the two things the publishable file exists not "
        "to carry",
    )
    p_caps.add_argument(
        "--reporter",
        default="anonymous",
        help="who to credit, and who to ask when a row raises a question. "
        "Defaults to anonymous: a diagnosis is worth having either way",
    )
    p_caps.add_argument(
        "--dump",
        action="store_true",
        help="also read every documented address band raw and keep it in the "
        "report, so a register nobody has mapped yet can still be studied "
        "later. Costs a few dozen extra reads; the serial's registers are "
        "blanked in the published copy",
    )
    p_caps.add_argument(
        "--passes",
        type=int,
        default=8,
        help="how many times to go round re-reading whatever has not "
        "answered yet (default 8). Raise it on an inverter that something "
        "else is polling hard; 1 disables the persistence entirely",
    )
    p_caps.add_argument(
        "--transport",
        choices=tuple(probe_asking.REPORTED_TRANSPORTS),
        help="how this reading reached the device, when you know. A WiNet-S "
        "answers identically wired and over WiFi, so no register can tell "
        "those apart -- this outranks the measurement, and both are kept in "
        "the document",
    )
    p_caps.add_argument(
        "--proxy",
        default="",
        choices=("", *probe_asking.PROXY_ANSWERS),
        help="whether a Modbus proxy is in the path -- modbus-proxy, evcc's, "
        "a Home Assistant add-on. It changes how the rest of the document "
        "should be read: a proxy holds one connection and lends it out, so "
        "blocks that never drop describe the proxy, and it rebuilds every "
        "frame, which can hide or create the length quirks layout.py exists "
        "for. 'unknown' is a real answer",
    )
    p_caps.add_argument(
        "--other-inverter",
        default="",
        choices=("", *probe_asking.OTHER_INVERTER_ANSWERS),
        help="whether a non-Sungrow inverter shares this installation. It "
        "explains a reading that otherwise looks like a fault: the Sungrow "
        "computes house load from its own output plus grid import, so a "
        "second inverter on the same meter makes every load figure low by "
        "exactly that inverter's output while every register answers "
        "normally",
    )
    p_caps.add_argument(
        "--other-inverter-detail",
        default="",
        help="what that other inverter is -- make and size, e.g. 'Fronius "
        "Symo 8.2'. Free text and **published in the document**, so keep "
        "serials, addresses and names out of it",
    )
    p_caps.add_argument(
        "--comment",
        default="",
        help="anything about this setup that no register reports, e.g. "
        "'master with battery' or 'slave, no battery'. Free text, and "
        "**published in the document**, so keep serials, addresses and names "
        "out of it",
    )
    p_caps.add_argument(
        "--battery",
        default="",
        help="the battery's **brand**, e.g. 'Pylontech Force H1, 14.4 kWh'. "
        "Only the brand needs saying: no register anywhere reports it. A "
        "Sungrow pack's model comes from register 5639 and its own module "
        "block, and even a third-party pack reports its charge and discharge "
        "power at 33047-33048",
    )
    p_caps.set_defaults(func=cmd_capabilities)

    p_dump = sub.add_parser(
        "dump", help="read a raw register range, to explore undocumented gaps"
    )
    p_dump.add_argument("host")
    p_dump.add_argument("--start", type=int, required=True, help="protocol address")
    p_dump.add_argument("--count", type=int, default=64)
    p_dump.add_argument("--space", choices=("input", "holding"), default="input")
    p_dump.add_argument("--unit", type=int, default=1)
    p_dump.add_argument("--block", type=int, default=16)
    p_dump.add_argument("--port", type=int, default=502)
    p_dump.add_argument("--timeout", type=float, default=5.0)
    p_dump.add_argument(
        "--save",
        nargs="?",
        const=str(HERE),
        help="write <label>.dump.json here (default: device-diagnosis/)",
    )
    p_dump.add_argument("--label")
    p_dump.set_defaults(func=cmd_dump)

    args = parser.parse_args()
    if args.command is None:
        # No subcommand: point at `sungrow_diagnosis.py`, rather than printing usage at
        # somebody who was told "run this and send me the file".
        # `sungrow_diagnosis.py` is the wizard, with the phases a diagnosis needs --
        # identifying every device before asking anything, the block read
        # test, the transcript and a summary -- and two ways in would mean two
        # answers to "how is this collected".
        print("For a full diagnosis, run the one entry point:\n")
        print(f"    {_run_command('sungrow_diagnosis.py')}\n")
        print("It finds the devices, asks what it cannot measure, and writes")
        print("the report. This script's subcommands are the pieces it uses:")
        print("  mdns, sweep, units, capabilities, dump -- see --help.")
        return 1
    return run(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
