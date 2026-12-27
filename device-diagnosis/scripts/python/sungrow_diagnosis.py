#!/usr/bin/env python3
# /// script
# requires-python = ">=3.13"
# dependencies = [
#     "sungrow-modbus==1.0.9",
#     "modbus-connection[tmodbus]==4.12.7",
#     "tzdata",
#     "zeroconf==0.152.0",
# ]
# ///
"""Scan a Sungrow installation and write one report -- run this file.

    ./diagnosis.sh            (Linux, macOS)
    diagnosis.cmd             (Windows, or double-click it)

The launchers fetch what this needs -- a Python and the `sungrow-modbus`
library, pinned in the header above -- through `uv`. In a checkout with the
library installed, `python3 sungrow_diagnosis.py` runs it directly.

Nothing else to remember: no flags, no order, no second command. It finds the
devices, asks the handful of things no register can answer, measures, and
prints what it found along with the path of the file to send back.

One entry point, because most of what a diagnosis needs is *testimony* --
which cable, is there a proxy, may the address be published -- rather than
settings, and testimony typed as flags into several commands in the right
order is where a transport gets recorded wrong or a block test runs against
the wrong client.

**The diagnosis reads, and writes only when it is told it may.** Its last
question asks whether the capability test may run after the reading: a short
forced charge and discharge, feed-in limitation switched on briefly, PV cut
for half a minute, the timed charge and discharge windows, the grid import
limit, a charge its heartbeat ends, a stop and start of the inverter -- each
put back and read back. Enter at that question is yes, after the whole list
has been read out; answered no, given `--capability-test no`, or run with no
terminal to answer at, nothing is written.
`./diagnosis.sh tests ...` hands everything after `tests` to
`sungrow_capability_test.py`, for its modes the diagnosis never needs: a dry run, a
restore, a start.

The phases run in an order that each earns:

1. **Find and identify every device**, before any question. Two addresses
   with the same serial are one inverter reached two ways, which changes
   every answer that follows.
2. **Ask.** The questions Modbus cannot answer, and the consent questions.
3. **Check the transport**, so a claim that contradicts the measurement can
   be re-asked rather than warned about afterwards.
4. **The block read test**, before the long poll: it is the measurement that
   only works on an idle inverter, and the poll is itself a few dozen block
   reads of contention. Its result also explains the poll's misses.
5. **Read the registers and save**, which is `probe.py capabilities --save`.
6. **The capability test**, only with leave given in step 2, folded into the
   document step 5 wrote -- after the reading, so a refusal or a restart
   cannot cost the reading.
7. **Say what was found**, rendered from the document that was written, so
   every claim in the summary is a value somebody can go and check.

One connection at a time throughout, and several devices strictly one after
another: a Sungrow grants very few Modbus sessions, and the surest way to
measure contention is to cause it.
"""

from __future__ import annotations

import argparse
import asyncio
import contextlib
from datetime import datetime
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

import blocks
import diagnosis_devices
import diagnosis_finding
import diagnosis_replay
import diagnosis_summary
import probe
import probe_asking
import probe_link
import sungrow_capability_test

from sungrow_modbus import block_test, dump as register_dump
from sungrow_modbus.block_test import ATTEMPTS, ROUNDS
from sungrow_modbus.capability_test import FORCED_EFFECT_W
from sungrow_modbus.diagnosis import async_read_6100, async_read_module
from sungrow_modbus.document_transport import connection_block, transport_contradiction

#: What the capability-test question may be answered with.
CAPABILITY_TEST_ANSWERS: tuple[str, ...] = ("no", "yes")

#: The capability-test question, asked last of the questions so the long part of
#: the run needs nobody at the keyboard. Every effect the test can have is
#: named, because leave given for less than it does is not leave.
CAPABILITY_TEST_QUESTION = f"""
  One last question, and the only one that lets this run write: a
  read-only diagnosis, or a diagnosis with capability tests.

  After the reading, the capability test can check that the integration writes
  each setting at the right scale: it writes a setting, reads it back, and
  watches what the inverter does. It asks the inverter for this:

    * a forced charge and a forced discharge of the battery at
      {FORCED_EFFECT_W:.0f} W, for less than a minute together;
    * feed-in limitation switched on for a few seconds where it is off,
      capping the export while it is;
    * PV generation cut for about half a minute, where the inverter has
      the register for it, and back within a minute more;
    * a forced-charging window around now, for a minute or two, where the
      inverter has the schedule: the battery charges a few percent, from
      the grid if there is no sun;
    * the discharge windows moved away from now for a minute or two, where
      the inverter has them: the house imports instead of using the battery;
    * grid import capped for about two minutes during a forced charge at
      {FORCED_EFFECT_W:.0f} W, from the grid if there is no sun, where the
      inverter has the site import limit;
    * a charge under External EMS at {FORCED_EFFECT_W:.0f} W for about 40
      seconds, from the grid if there is no sun, which the inverter has to
      end by itself when its heartbeat runs out;
    * a stop and a start of the inverter. Stopped within seconds, running
      again after 3 to 4 minutes in daylight and over 6 at night. While it
      is stopped there is no PV production, the battery is idle, backup
      output drops, and Home Assistant and the app see it unavailable.

  Every setting it touches is saved first, and put back and read back at
  the end -- whatever happens. If anything cannot be put back the run says
  so, keeps the saved copy, and prints the one command that restores it.
"""


class Tee:
    """Write to the terminal and to the transcript at once.

    A transcript rather than a shell redirect, for one reason: whoever runs
    this is usually being walked through it, and "run this and send me both
    files" fails at the step where they have to remember `| tee`. Line
    buffered, so the file is complete even if the run is interrupted --
    which, on an inverter that hangs up, it sometimes is.
    """

    def __init__(self, stream, path: Path):
        """Open the transcript beside the stream it mirrors."""
        self._stream = stream
        self._file = path.open("a", encoding="utf-8", buffering=1)

    def write(self, text: str) -> int:
        """Write to both, and never let the transcript break the run."""
        with contextlib.suppress(Exception):
            self._file.write(text)
        return self._stream.write(text)

    def flush(self) -> None:
        """Flush both."""
        with contextlib.suppress(Exception):
            self._file.flush()
        self._stream.flush()

    def isatty(self) -> bool:
        """Answer for the terminal, so the progress bars still redraw."""
        return self._stream.isatty()

    def close(self) -> None:
        """Close the transcript, leaving the terminal alone."""
        with contextlib.suppress(Exception):
            self._file.close()


def _library() -> str:
    """Say which `sungrow-modbus` this runs on, and whether it is a release.

    The version alone cannot tell: a source tree carries the version of the
    release it is heading for, and the tree and PyPI can both say one version
    while only one of them has the code being tested. What can tell is
    `direct_url.json`, which an installer writes for a library installed from
    a path -- `SUNGROW_MODBUS_LIBRARY`, `make scan-local`, an editable install
    -- and never for one fetched from an index.
    """
    from importlib.metadata import PackageNotFoundError, distribution

    try:
        dist = distribution("sungrow-modbus")
    except PackageNotFoundError:
        return "(version unknown)"
    try:
        origin = json.loads(dist.read_text("direct_url.json") or "null")
    except ValueError:
        origin = None
    if not isinstance(origin, dict):
        return f"{dist.version}, the PyPI package"
    where = str(origin.get("url", "")).removeprefix("file://")
    kind = "source" if "dir_info" in origin else "wheel"
    return f"{dist.version} from the {kind} {where} -- NOT a release"


def _preamble(echo, transcript: Path) -> None:
    """Say what this is, what it will do, and what it will not do."""
    echo("=" * 72)
    echo("Sungrow device diagnosis")
    echo("=" * 72)
    echo("")
    echo("  Two modes, chosen by the last question:")
    echo("    * read-only diagnosis -- reads registers and writes nothing, and")
    echo("      reports which feature sets your inverter answers for;")
    echo("    * diagnosis with capability tests -- the same reading, then the")
    echo("      capability test writes each setting, checks it and puts it back,")
    echo("      and the report says which features it confirmed.")
    echo("  Enter at that question runs the tests; with nobody at a terminal")
    echo("  the diagnosis is read-only. Nothing is written before the reading")
    echo("  is done.")
    echo("")
    echo("  What it does, in order:")
    echo("    1  find the devices on your network and ask each one who it is")
    echo("    2  ask you the few things no register can answer")
    echo("    3  work out how the reading reaches the device")
    echo("    4  test the block reads the integration makes")
    echo("    5  read every register in the map, sweep the raw register bands,")
    echo("       and write the report")
    echo("    6  the capability test, only if you allowed it")
    echo("    7  print what it found")
    echo("")
    echo(f"  Library         sungrow-modbus {_library()}")
    echo("                  (the package the Home Assistant integration uses)")
    started = datetime.now().astimezone().isoformat(timespec="seconds")
    echo(f"  Started         {started}")
    echo(f"  Transcript      {transcript}")
    echo("")


#: What `--pollers` may say. `probe_asking._ask_about_pollers` returns the same.
POLLER_ANSWERS: tuple[str, ...] = ("no", "yes")


async def _ask_all(entry: diagnosis_finding.Found, args, echo) -> argparse.Namespace:
    """Ask the questions no register can answer, for one device.

    Every prompt goes to stderr while this runs, so the transcript and the
    summary carry the answers rather than six-line menus and half-typed
    lines. What was answered is printed afterwards, once, as a block.
    """
    echo("-" * 72)
    echo(f"2  Questions for {entry.host}:{entry.port}")
    echo("-" * 72)
    answers = argparse.Namespace(
        host=entry.host,
        port=entry.port,
        unit=entry.unit,
        timeout=args.timeout,
        passes=args.passes,
        save=None,
        label=None,
    )
    with contextlib.redirect_stdout(sys.stderr):
        answers.pollers = args.pollers or probe_asking._ask_about_pollers()
        if args.unit is None:
            print()
            print("  Every Modbus device on an endpoint has a number, its unit id")
            print("  or 'device address'. A Sungrow inverter is 1 unless somebody")
            print("  changed it, and 1 is what its app and its manual assume. A")
            print("  battery, a wallbox and a second inverter have their own, and")
            print("  this scan finds those by itself -- so unless you have been")
            print("  told otherwise, press Enter.")
            if entry.unit != 1:
                # Say why the default is not the number the paragraph above
                # just called usual, or it reads as a mistake.
                print()
                print(f"  This device answered on unit {entry.unit}, so that is the")
                print("  default below. A second inverter in a master/slave cluster")
                print("  has its own device address, and 2 is what one measured.")
            answers.unit = probe_asking._ask_unit(entry.unit)
        answers.transport_given = args.transport is not None
        answers.transport = args.transport or probe_asking._ask_transport()
        answers.proxy = args.proxy or probe_asking._ask_proxy()
        if args.other_inverter:
            answers.other_inverter = args.other_inverter
            answers.other_inverter_detail = (
                (args.other_inverter_detail or "")
                if args.other_inverter == "yes"
                else ""
            )
        else:
            answers.other_inverter, answers.other_inverter_detail = (
                probe_asking._ask_other_inverter()
            )
        # Always, and not asked: the raw bands are where registers nothing
        # maps were found -- the inverter's clock, 45 holding registers that
        # answer real values -- and a diagnosis is the only thing that reads them.
        answers.dump = True
        answers.address = args.address or probe_asking._ask_address(entry.host)
        answers.reporter = (
            args.reporter
            if args.reporter is not None
            else probe_asking._ask(
                "Who is reporting this, to credit and to ask (blank for anonymous)",
                "anonymous",
            )
        )
        answers.comment = (
            args.comment
            if args.comment is not None
            else probe_asking._ask("Anything else worth recording (blank to skip)")
        )
        if args.battery is None:
            print()
            print("  One more, and the registers may settle it without asking:")
            print("  reading what this device says about its battery. A few")
            print("  seconds, or up to half a minute over a slow link.")
    answers.battery = (
        args.battery
        if args.battery is not None
        else await probe_asking._ask_battery(entry.host, answers.port, answers.unit)
    )
    # Only with the owner's yes, a tail given as a flag included: the replay
    # line it goes into is published.
    answers.address_tail = (
        (args.address_tail or probe.last_two_octets(entry.host))
        if answers.address == "two_octets"
        else None
    )
    answers.capability_test = _ask_capability_test(args)
    # The command that repeats this diagnosis without a single question: every
    # answer as a flag, the host a placeholder. Published as `command_line`;
    # a `probe.py capabilities` line would repeat the reading but skip the
    # block read test, so it would not be this run.
    answers.command_line = diagnosis_replay.replay_command(answers)
    echo("")
    echo("  Answered:")
    for label, value in (
        ("unit id", answers.unit),
        # The first of the four, not the second: the second is the sentence a
        # *document* carries and is empty for "not sure", which read here as
        # though the question had not been asked.
        ("transport", probe_asking.REPORTED_TRANSPORTS[answers.transport][0]),
        ("behind a proxy", answers.proxy),
        (
            "another inverter",
            answers.other_inverter_detail or answers.other_inverter,
        ),
        ("address in the file", answers.address),
        ("reporter", answers.reporter),
        ("comment", answers.comment or "(none)"),
        ("battery", answers.battery or "(read from the registers)"),
        ("capability test", answers.capability_test),
    ):
        echo(f"    {label:<22} {value}")
    echo("")
    # Printed **after** the last question so it carries every answer, and
    # before the reading rather than only into the file: the moment somebody
    # wants it is the moment they realise they would have to answer the
    # questions again, and a run that dies halfway leaves them nothing
    # otherwise. With the real host, since this screen is theirs.
    diagnosis_replay._echo_replay(
        echo, diagnosis_replay.replay_command(answers, host=entry.host)
    )
    echo("")
    echo("  Starting now, and this is the long part: two registers that say")
    echo("  how the reading reaches the device, then every block read the")
    raw = sum(count for _space, _start, count, _why in register_dump.DUMP_BANDS)
    echo(f"  integration makes, then the whole register map, then {raw} raw")
    echo("  addresses. Over a slow link that can take a quarter of an hour, and")
    echo("  it will look stuck more than once. Every step says what it is")
    echo("  waiting for.")
    echo("")
    return answers


def _ask_capability_test(args) -> str:
    """Ask whether the capability test may run, defaulting to yes.

    The test is what the project asks for (#786), so Enter runs it -- but only
    at a terminal, after every effect has been read out: that is the leave.
    Nobody at a terminal is a no: leave to write is never assumed, and a run
    piped from somewhere else has nobody to give it. So is input that ends at
    the question (Ctrl+D, a session that dropped): nobody pressed Enter.
    """
    if args.capability_test is not None:
        return args.capability_test
    if not sys.stdin.isatty():
        return "no"
    with contextlib.redirect_stdout(sys.stderr):
        print(CAPABILITY_TEST_QUESTION)
        allowed = probe_asking._ask_yes(
            "Run the capability tests after the reading, restart included?",
            True,
            eof=False,
        )
    return "yes" if allowed else "no"


async def _check_transport(
    entry: diagnosis_finding.Found, answers, echo
) -> diagnosis_summary.Transport:
    """Measure how we got in, and re-ask if the answer contradicts it.

    Two signals, both from the specification rather than inferred: registers
    6100-6195 are documented as unsupported through a WiNet-S or Logger, and
    register 13265 names the communication module if one is fitted. Read
    here, before the long poll, so a disagreement is a question rather than a
    warning printed after the fact.
    """
    echo("-" * 72)
    echo("3  How the reading reaches the device")
    echo("-" * 72)

    connection = probe.ModbusConnection(
        probe_link.link_params(entry.host, entry.port),
        timeout=answers.timeout,
    )
    try:
        unit = connection.for_unit(answers.unit)
        state_6100 = await async_read_6100(unit, attempts=probe_link.IDENTITY_ATTEMPTS)
        module = await async_read_module(unit)
    finally:
        await connection.close()

    # A WiNet-S serves a web interface; an inverter's own LAN port does not.
    # A third signal, and the only one that does not come from a register.
    web_ui = await probe_link._tcp_open(
        entry.host, 443, 1.0
    ) or await probe_link._tcp_open(entry.host, 80, 1.0)
    verdict = str(connection_block(state_6100, module)["verdict"])
    echo(f"  register 6100        {state_6100}")
    echo(f"  register 13265       {module or 'no module named'}")
    echo(f"  port 80 or 443       {'open' if web_ui else 'refused'}")
    echo(f"  verdict              {verdict}")

    contradiction = transport_contradiction(verdict, answers.transport)
    if contradiction is not None:
        measured, reported = contradiction
        echo("")
        echo("  This contradicts the answer given above.")
        echo(f"    measured   {measured}")
        echo(f"    you said   {reported}")
        if getattr(answers, "transport_given", False):
            # Given as a flag, so kept: a replay must not stop to ask, and
            # the document records the answer beside the measurement anyway.
            echo("  kept as given by --transport; the document records both")
            return diagnosis_summary.Transport(state_6100, module, verdict, web_ui)
        with contextlib.redirect_stdout(sys.stderr):
            print("\n  The measurement is usually right: it is two registers and")
            print("  a port, and the same house can have both routes.")
            if probe_asking._ask_yes(
                "Change the answer to match the measurement?", True
            ):
                answers.transport = (
                    "direct_lan" if measured.startswith("direct") else "winet"
                )
                echo(f"  answer changed to    {answers.transport}")
    return diagnosis_summary.Transport(state_6100, module, verdict, web_ui)


async def _block_test(
    entry: diagnosis_finding.Found, answers, echo
) -> tuple[block_test.Outcome, str] | None:
    """Run the block read test as a phase, not as an afterthought.

    Every block the integration issues, read the way the integration reads
    it. This is where a register that takes a whole tier down shows up, and
    it has to run before the register poll: the poll is itself block reads,
    and this measurement only means anything on an idle link.
    """
    echo("-" * 72)
    echo("4  Block read test")
    echo("-" * 72)
    to_read = await block_test.inverter_blocks()
    echo("  plan    the library's own block reads, recorded from the poll")
    client = blocks.client_for(
        entry.host, answers.port, answers.unit, answers.timeout, 0.05
    )
    echo(f"  client  {client.label}")
    echo(f"  {len(to_read)} blocks, {ROUNDS} rounds, {ATTEMPTS} attempts each")
    # Said out loud because this is the phase that has to be bounded, and
    # somebody watching a run that has gone quiet needs to know it will end.
    echo(
        f"  whatever never answers is then narrowed, {block_test.NARROW_BUDGET:.0f}s "
        "in total\n"
    )
    try:
        outcome = await blocks.measure(
            client, to_read, attempts=ATTEMPTS, rounds=ROUNDS, echo=echo
        )
    except OSError as error:
        echo(f"  the block read test could not run: {error}")
        return None
    finally:
        await client.close()
    # Its own advice follows (`_advice`), worded for the transport it measured.
    blocks.report(outcome, echo=echo, advise=False)
    echo("")
    return outcome, client.label


async def _diagnosis(
    entry: diagnosis_finding.Found, args, echo
) -> diagnosis_summary.Outcome:
    """Take one device through every phase and return what it produced."""
    answers = await _ask_all(entry, args, echo)
    transport = await _check_transport(entry, answers, echo)
    # Again, because the transport check may have changed an answer.
    answers.command_line = diagnosis_replay.replay_command(answers)
    tested = await _block_test(entry, answers, echo)
    outcome, client = tested or (None, None)

    echo("-" * 72)
    echo("5  Reading the registers")
    echo("-" * 72)
    documents = diagnosis_replay._workspace()
    answers.save = str(documents)
    # Handed over before the document is written, so the block evidence is
    # published rather than left in a transcript the contributor keeps.
    answers.block_read_test = _block_document(outcome, client)
    answers.network_names = await diagnosis_finding._network_names(
        entry.host, [entry.who.serial if entry.who else None]
    )
    reading = await probe.capabilities(answers)
    echo("")
    code = diagnosis_summary._code_for(reading, transport, answers)

    control_code = None
    if answers.capability_test == "yes" and reading.written and code != 1:
        control_code = await _capability_test(
            entry, answers, reading.written[0], args, echo
        )
        if control_code == 5:
            code = 5

    return diagnosis_summary.Outcome(
        found=entry,
        unit=answers.unit,
        document=reading.document,
        written=reading.written,
        transport=transport,
        reported_transport=answers.transport,
        block_outcome=outcome,
        code=code,
        control_code=control_code,
    )


def control_arguments(
    entry: diagnosis_finding.Found, answers, document: Path, *, simulated: bool = False
) -> list[str]:
    """Return the capability test's command line for the leave given in step 2.

    One yes covers everything the question named, so the restart, the
    export-limit lift, the PV cut, both timed windows, the import limit and
    the EMS heartbeat are all on.
    `--allow-dark` because the readback half finds a factor-ten error with or
    without the sun, and refusing a run for want of it would refuse the one
    the person agreed to.
    `--yes` because the leave was given among the questions, and the run must
    not stop to ask it again a quarter of an hour later.
    """
    line = [
        entry.host,
        "--port",
        str(answers.port),
        "--unit",
        str(answers.unit),
        "--timeout",
        f"{answers.timeout:g}",
        "--merge-into",
        str(document),
    ]
    if simulated:
        # A simulator has nothing to restart and no behaviour to watch.
        return [*line, "--simulated", "--no-restart"]
    return [
        *line,
        "--restart",
        "--enable-export-limit",
        "--cut-pv",
        "--charge-window",
        "--discharge-window",
        "--import-limit",
        "--ems-heartbeat",
        "--allow-dark",
        "--yes",
    ]


async def _capability_test(
    entry: diagnosis_finding.Found, answers, document: Path, args, echo
) -> int:
    """Run the capability test against the device just read, into its document."""
    echo("-" * 72)
    echo("6  Capability test")
    echo("-" * 72)
    echo("  Pausing 10s so the reading's session is closed before this one")
    echo("  opens; a Sungrow grants very few.")
    await asyncio.sleep(10)
    line = control_arguments(entry, answers, document, simulated=args.simulated)
    control = sungrow_capability_test._parser().parse_args(line)
    code = await sungrow_capability_test.async_main(control, probe_link.LINK_DROPS)
    echo("")
    return code


def _block_document(
    outcome: block_test.Outcome | None, client: str | None = None
) -> dict | None:
    """Render a block read test for the published document, or None.

    The measurement `src/sungrow_modbus/hybrid_inverter/layout.py` is ever changed
    from. Published, not left in the transcript -- the file a contributor is
    told to *keep*, because it carries their real address -- so a maintainer
    reading a submitted document can see which of the integration's reads
    that device would fail.

    Three lists rather than one, because the distinction is the whole point of
    the tool and a reader must not have to reconstruct it:

    * `answered` -- read at least once. Nothing to do.
    * `never_answered` -- failed every round while its neighbours answered.
      The only shape that belongs in `layout.py`, and only then if it failed
      *outright*: a range marked `not narrowed` names no register, and a read
      that only timed out cannot tell a silent inverter from a lost answer.
    * `intermittent` -- answered sometimes. Contention, not a fault, and
      re-running on a quiet inverter is the fix.

    Carries no host and no serial: block numbers and outcome words only.
    `client` is the label of the client that measured, which decides what
    the rest means: the library rejects a padded frame, the strict raw socket
    names the count that would read it.
    """
    if outcome is None:
        return None
    return block_test.document(
        outcome,
        rounds=ROUNDS,
        attempts=ATTEMPTS,
        client=client,
        reconnects=outcome.reconnects,
    )


async def run(args) -> int:
    """Run the whole scan, and return the exit code."""
    private = diagnosis_replay._workspace()
    private.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().astimezone().strftime("%Y%m%d-%H%M%S")
    transcript = private / f"sungrow-scan-{stamp}.log"

    out = Tee(sys.stdout, transcript)
    errors = Tee(sys.stderr, transcript)
    sys.stdout, sys.stderr = out, errors

    def echo(text: str = "") -> None:
        print(text, file=out, flush=True)

    try:
        _preamble(echo, transcript)
        echo("  A report is written to send. A private session log is also kept")
        echo("  beside it, and holds the real serial number and address.")
        echo("")

        try:
            found = await diagnosis_finding._find(args, echo)
        except ValueError as error:
            echo(f"  {error}")
            return _finish(2, echo)
        if found or diagnosis_finding._WALLBOXES:
            await diagnosis_finding._browse(echo)
        if (
            not found
            and not diagnosis_finding._WALLBOXES
            and not diagnosis_finding._MANAGERS
            and not diagnosis_finding._STRING_INVERTERS
        ):
            echo("  Nothing to scan.")
            return _finish(1, echo)

        results = []
        device_codes: list[int] = []
        for number, entry in enumerate(found, 1):
            if number > 1:
                echo("  Pausing 10s so the previous session is closed before the")
                echo("  next one opens; a Sungrow grants very few.")
                await asyncio.sleep(10)
            try:
                results.append(await _diagnosis(entry, args, echo))
            except SystemExit:
                raise
            except (OSError, RuntimeError, probe.ModbusError) as error:
                echo(f"  {entry.host}:{entry.port} failed: {error}")
                # Counted, or a device that answered would end the run on 0.
                device_codes.append(1)
        for found_sg in diagnosis_finding._STRING_INVERTERS:
            if results or device_codes:
                echo("  Pausing 10s before the next device.")
                await asyncio.sleep(10)
            device_codes.append(
                await diagnosis_devices._diagnosis_string_inverter(found_sg, args, echo)
            )
        for found_wallbox in diagnosis_finding._WALLBOXES:
            if results or device_codes:
                echo("  Pausing 10s before the next device.")
                await asyncio.sleep(10)
            device_codes.append(
                await diagnosis_devices._diagnosis_wallbox(found_wallbox, args, echo)
            )
        await diagnosis_devices._find_loggers_behind(results, echo)
        for found_manager in diagnosis_finding._MANAGERS:
            if results or device_codes:
                echo("  Pausing 10s before the next device.")
                await asyncio.sleep(10)
            device_codes.append(
                await diagnosis_devices._diagnosis_ihomemanager(
                    found_manager, args, echo
                )
            )
        if not results and not device_codes:
            diagnosis_summary._summary_unreadable(echo)
            return _finish(1, echo)

        if results:
            diagnosis_summary._summary(results, echo)
        else:
            # No inverter's summary to carry it: said on its own.
            diagnosis_summary._summary_unreadable(echo)
        return _finish(
            diagnosis_summary._worst(
                [result.code for result in results] + device_codes
            ),
            echo,
        )
    finally:
        sys.stdout, sys.stderr = out._stream, errors._stream
        out.close()
        errors.close()


def _finish(code: int, echo) -> int:
    """Print the code and the sentence it means, and return it."""
    sentence = probe_link.link_drops_sentence(probe_link.LINK_DROPS.count, "scan")
    if sentence:
        echo(sentence)
        echo("")
    echo(f"exit {code} -- {diagnosis_summary.CODES[code]}.")
    return code


def _parser() -> argparse.ArgumentParser:
    """Return the command line: the addresses, and a flag for every answer."""
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "host",
        nargs="*",
        help="address(es) to scan. Omit to sweep the network and choose.",
    )
    parser.add_argument(
        "--address-tail",
        help="reuse a previous diagnosis tail, combining it with this LAN prefix",
    )
    parser.add_argument("--port", type=int, default=502)
    parser.add_argument("--timeout", type=float, default=10.0)
    parser.add_argument("--passes", type=int, default=8)
    answers = parser.add_argument_group(
        "answers",
        "Each answers one question, which is then not asked. A document's "
        "command_line gives all of them, so it repeats a diagnosis without "
        "asking anything. They apply to every device this run diagnoses.",
    )
    answers.add_argument(
        "--unit", type=int, help="the inverter's unit id (device address)"
    )
    answers.add_argument(
        "--pollers",
        choices=POLLER_ANSWERS,
        help="whether anything else is polling the inverter right now; "
        "'yes' carries on anyway",
    )
    answers.add_argument(
        "--transport",
        choices=tuple(probe_asking.REPORTED_TRANSPORTS),
        help="how this reading reaches the device. Kept as given when the "
        "measurement disagrees; the document records both",
    )
    answers.add_argument("--proxy", choices=tuple(probe_asking.PROXY_ANSWERS))
    answers.add_argument(
        "--other-inverter", choices=tuple(probe_asking.OTHER_INVERTER_ANSWERS)
    )
    answers.add_argument(
        "--other-inverter-detail",
        help="make and size of that inverter; published, so no serials",
    )
    answers.add_argument(
        "--address",
        choices=probe_asking.ADDRESS_ANSWERS,
        help="whether the document may carry the last two octets of the address",
    )
    answers.add_argument("--reporter", help="who to credit; published")
    answers.add_argument("--comment", help="free text; published, so no serials")
    answers.add_argument(
        "--battery",
        help="the battery's brand, where no register reports it ('' for none)",
    )
    answers.add_argument(
        "--capability-test",
        choices=CAPABILITY_TEST_ANSWERS,
        help="whether the capability test may run after the reading: a short forced "
        "charge and discharge, feed-in limitation for seconds, PV cut for about "
        "a minute, a forced-charging window and the discharge windows moved for "
        "a minute or two, grid import capped during a forced charge, a charge "
        "under External EMS for under a minute, and a restart of the inverter, "
        "each put back afterwards",
    )
    parser.add_argument(
        "--simulated",
        action="store_true",
        help="the device is a simulator: the capability test, if allowed, writes "
        "without a restart and stamps its result as evidence about nothing",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Parse the arguments and run.

    `tests` first hands everything after it to the capability test, so the one
    launcher reaches every mode of it -- the restore above all, which is the
    way out of exit 5 for somebody who has only this folder.
    """
    # First of all, and above the dispatch below: a console that cannot
    # encode U+FFFD kills a run part way through, and `Tee.write` returns the
    # console's write unguarded where it suppresses the transcript's. The
    # register this reaches here is 13265's module name, read raw from the
    # device. `probe.use_utf8_console` says what it costs and why.
    probe.use_utf8_console()

    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["tests"]:
        return sungrow_capability_test.main(argv[1:])
    args = _parser().parse_args(argv)
    if args.address_tail and args.host:
        # A host given outright wins: the tail is only a way to rebuild one,
        # from a prefix guessed off the local route -- which in a container is
        # the bridge's, not the LAN's. A tail that contradicts the host is a
        # pasted line meant for another device, so it is refused, not mixed in.
        tail = [part.lstrip("0") or "0" for part in args.address_tail.split(".")]
        wrong = [
            host
            for host in args.host
            if probe.last_two_octets(host)
            != probe.last_two_octets(f"0.0.{'.'.join(tail)}")
        ]
        if wrong:
            print(
                f"--address-tail {args.address_tail} does not match "
                f"{', '.join(wrong)}; drop one of them"
            )
            return 2
    elif args.address_tail:
        try:
            args.host = [probe_asking.host_from_tail(args.address_tail)]
        except (OSError, ValueError) as error:
            print(f"cannot reconstruct address from --address-tail: {error}")
            return 2
        print(
            f"--address-tail {args.address_tail} on this machine's LAN prefix "
            f"is {args.host[0]}; if that is not the inverter, give its address"
        )
    probe_link.count_link_drops()
    try:
        return probe.run(run(args))
    except KeyboardInterrupt:
        # What the capability test recorded, not the flag: leave given at the
        # prompt is on `answers`, never on `args`.
        started = sungrow_capability_test._SNAPSHOTS
        left = [path for path in started if path.exists()]
        if left:
            print(
                "\nStopped during the capability test. Its snapshot is still on "
                "disk, so the house may carry its values: "
                f"`{sungrow_capability_test.interrupted_command(left[-1])}` "
                "restores it."
            )
            return 5
        if started:
            print("\nStopped. The capability test put back what it wrote.")
            return 1
        print("\nStopped. Nothing was written to your inverter.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
