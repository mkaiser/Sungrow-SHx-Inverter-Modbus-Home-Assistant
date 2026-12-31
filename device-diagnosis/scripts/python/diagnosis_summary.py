"""What a diagnosis came to: its exit code, and the summary at the end."""

from __future__ import annotations

import json
from pathlib import Path
import textwrap
from typing import NamedTuple

import diagnosis_finding
import probe
import sungrow_capability_test

from sungrow_modbus import block_test, features, model_for
from sungrow_modbus.diagnosis import next_steps
from sungrow_modbus.diagnosis_document import capability_test_block, collected_nothing
from sungrow_modbus.document_transport import claim_of, transport_contradiction

#: Exit codes, and the sentence each one means. Printed as the last line,
#: because a pasted transcript loses `$?`.
CODES = {
    0: "the scan completed and every device produced a whole document",
    1: "nothing was collected",
    2: "this cannot run here",
    3: "collected, but something the filename claims did not read",
    4: "collected, but the reported transport contradicts the measurement",
    5: "the capability test left something changed -- run the --restore line above",
}

#: Worst-first ordering for a run over several devices. `max()` on the codes
#: themselves gets this wrong -- 2 is not worse than 4 by arithmetic, it is
#: worse because nothing ran at all. 5 is worst of all: it is the one code
#: that means a house is left changed.
SEVERITY = (0, 3, 4, 1, 2, 5)


class Transport(NamedTuple):
    """What the wire says about how we got in."""

    state_6100: str
    """`answered`, `refused` (an exception response) or `no answer` (the link)."""
    module_named: str | None
    verdict: str
    web_ui: bool


class Outcome(NamedTuple):
    """One device's diagnosis, for the summary and for the exit code."""

    found: diagnosis_finding.Found
    #: What was actually diagnosed, which is the unit the *answers* named --
    #: not the default `Found` was built with.
    unit: int
    document: dict
    written: list[Path]
    transport: Transport | None
    reported_transport: str
    block_outcome: block_test.Outcome | None
    code: int
    #: The capability test's own exit code, or None where it did not run.
    control_code: int | None = None


def _code_for(reading: probe.Reading, transport: Transport, answers) -> int:
    """Return the exit code for one device.

    The code describes the *scan*, not the inverter. A run that finds three
    refusing registers is the most useful kind there is and exits 0; a run
    whose filename under-claims because the device type did not read exits 3,
    because nobody reading the file afterwards can see that.
    """
    # Before anything else: a document of nothing is not a degraded document.
    # A link that went away before the first read leaves every field missing,
    # which is 1, not 3 -- "the filename under-claims" would announce an
    # empty file as the one to send.
    if collected_nothing(reading.document):
        return 1
    # `capabilities` computes this for exactly this purpose: the fields whose
    # absence the *filename* hides. A document carries no model name -- only
    # the device type code, because naming it is the reader's job -- so
    # checking for one here would report every healthy scan as degraded.
    if reading.missing:
        return 3
    if transport and transport_contradiction(transport.verdict, answers.transport):
        return 4
    return 0


def _summary(results: list[Outcome], echo) -> None:
    """Say what was found, in the order the questions arrived.

    Three markers, in plain words so they survive being pasted anywhere:
    `read` came off the wire, `said` a person typed it, `n/a` nothing
    established it. That mirrors the document's own split between measurements
    and `user_inputs`, which exists precisely so a claim is never read as a
    reading.

    Everything quoted here comes from the document that was written, which is
    what makes it paste-safe: the document carries a LAN address at most
    and a stand-in serial, so this cannot carry more.
    """
    for result in results:
        document = result.document
        device = document.get("device", {})
        readings = document.get("readings", {})
        inputs = document.get("user_inputs", {})
        label = result.written[0].stem if result.written else "(not written)"
        tail = document.get("ip_address_last_two_octets", "hidden")

        echo("=" * 72)
        echo("What this scan found")
        echo(f"{label}    tail {tail}, unit {result.unit}")
        echo("=" * 72)
        echo("")
        echo("  The machine")
        code = device.get("device_type_code")
        named = model_for(int(code, 16)) if code else None
        echo(f"  read  model            {named or 'not in the model table'} ({code})")
        echo(f"  read  output           {device.get('output_type') or 'not read'}")
        stand_in = device.get("serial_anonymized_hashed", "not read")
        echo(f"  read  serial           {stand_in} (stand-in)")
        echo("")
        echo("  The way in")
        if result.transport is not None:
            echo(f"  read  verdict          {result.transport.verdict}")
            echo(f"  read  register 6100    {result.transport.state_6100}")
            echo(
                "  read  register 13265   "
                f"{result.transport.module_named or 'no module named'}"
            )
            ports = (
                "open, consistent with a dongle"
                if result.transport.web_ui
                else "refused, consistent with an inverter's own LAN port"
            )
            echo(f"  read  ports 80, 443    {ports}")
        echo(f"  said  transport        {inputs.get('transport', 'not said')}")
        echo("  n/a   wired or WiFi    not determinable over Modbus")
        echo("")
        echo("  What answered")
        values = readings.get("values", {})
        answered = sum(1 for value in values.values() if value is not None)
        echo(f"  read  decoded fields   {answered} of {len(values)}")
        missed = readings.get("components_that_did_not_answer", [])
        if missed:
            echo(f"  read  components       {len(missed)} missed as a whole:")
            for name in missed:
                echo(f"        {name}")
        else:
            echo("  read  components       every one answered as a whole block")
        salvaged = readings.get("fields_read_individually", [])
        if salvaged:
            echo(
                f"  read  salvaged         {len(salvaged)} field(s) read one at "
                "a time, so from different moments than their neighbours"
            )
        dump = document.get("register_dump")
        if dump:
            echo(f"  read  register dump    {dump.get('summary', 'written')}")
        framing = document.get("read_framing")
        if framing:
            differs = framing.get("differs", [])
            named = ", ".join(str(e["register"]) for e in differs[:8])
            echo(
                f"  read  alone vs block   {len(differs)} of "
                f"{framing.get('compared', 0)} differ"
                + (f": {named}" if named else "")
                + (" (budget ended it)" if framing.get("not_reached") else "")
            )
        echo("")
        _summary_blocks(result, echo)
        _summary_actions(result, echo)
        _summary_features(result, echo)
        echo("  Told to this run, not measured")
        for key in sorted(inputs):
            # An empty answer is not silence. The battery question is only
            # *asked* when the registers cannot settle it -- a Sungrow pack
            # answers its own module block, so the run reads the model and
            # says nothing -- and "(not answered)" would read as though
            # somebody had shrugged at it.
            echo(f"  said  {key:<16} {inputs[key] or '(not asked -- read instead)'}")
        echo("")
        echo("  Diagnosis has been written to")
        for path in result.written:
            echo(f"        {path}")
            echo("")
            _summary_control(result, path, echo)
        echo("=" * 72)
        echo("")
    _summary_unreadable(echo)


def _summary_features(result: Outcome, echo) -> None:
    """Say which feature sets the diagnosis found, and how far it tested each.

    From the written document where there is one, because the capability
    test merges its block into the file after the reading: only the file has
    both halves.
    """
    document = result.document
    if result.written:
        try:
            document = json.loads(result.written[0].read_text(encoding="utf-8"))
        except (OSError, ValueError):
            document = result.document
    rows = document.get("features") or features.feature_report(document)
    echo("  Feature sets")
    for line in features.format_report(rows):
        echo(f"  read  {line}")
    if result.control_code is None:
        echo("        The capability test did not run: readable is as far as a")
        echo("        read-only diagnosis goes.")
    echo("")


def _holds_capability_test(path: Path) -> bool:
    """Whether the written document took the run: a merge can be refused."""
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return capability_test_block(document) is not None


def _summary_control(result: Outcome, path: Path, echo) -> None:
    """Say what the capability test did, or how to run it later."""
    if result.control_code is not None:
        means = sungrow_capability_test.CODES[result.control_code]
        echo(f"  The capability test: {means} (exit {result.control_code}).")
        if _holds_capability_test(path):
            echo("  Its result is in the document above.")
        else:
            echo("  The document above does not hold a result of it.")
        return
    # The address is a placeholder, as in every published command line: this
    # summary is pasted into issues, and the run's own screen named the host.
    echo("  The capability test did not run. To run it later, into this document,")
    echo("  with <host> the address this run read:")
    echo(
        f"        {probe.launcher()} tests <host> "
        + probe.joined(
            [
                "--port",
                str(result.found.port),
                "--unit",
                str(result.unit),
                "--merge-into",
                str(path),
            ]
        )
    )


def _summary_blocks(result: Outcome, echo) -> None:
    """Report the block read test, in the words `layout.py` quotes."""
    echo("  The block read test")
    outcome = result.block_outcome
    if outcome is None:
        echo("  n/a   did not run")
        echo("")
        return
    total = len(outcome.tally)
    ok = total - len(outcome.failing)
    echo(f"  read  blocks           {ok} of {total} answered")
    for block in outcome.failing:
        echo(
            f"        {block.space} {block.address} x{block.count} in "
            f"{block.component}   <-- never answered"
        )
    for block in outcome.intermittent:
        echo(
            f"        {block.space} {block.address} x{block.count} in "
            f"{block.component}   <-- intermittent, so contention rather than "
            "a fault"
        )
    echo("")


def _summary_unreadable(echo) -> None:
    """Say what answered on 516 and was not read, or say nothing.

    A sweep found Modbus inside TLS there, and no wallbox, Logger,
    iHomeManager or inverter answered through it. Said as a finding: a user
    told there is nothing on 516 would be told something false.

    Once for the run, and as a count per port: the summary is what gets
    pasted, and nobody was asked whether these hosts' addresses may go out.
    """
    if not diagnosis_finding._UNREADABLE:
        return
    echo("  Answered, and nothing this diagnosis knows was behind it")
    ports = [port for _host, port in diagnosis_finding._UNREADABLE]
    for port in sorted(set(ports)):
        echo(f"  read  {ports.count(port)} address(es), port {port}")
    echo("        Modbus over TLS, as a WiNet-S serves it, but no inverter,")
    echo("        wallbox, Logger or iHomeManager answered through it. A dongle")
    echo("        short of sessions looks like this: stop whatever else polls it,")
    echo("        wait 90 seconds and run this again.")
    echo("")


def _advice(finding: block_test.Finding) -> str:
    """Say what a block-test finding means to the person who ran the diagnosis."""
    Advice = block_test.Advice
    if finding.advice is Advice.FORWARDING_LIMIT:
        return (
            "This reading came through a communication module, which forwards "
            "fewer measuring points than the inverter's own LAN port -- so this "
            "may be a forwarding limit rather than a register fault. Read the "
            "same registers directly before touching "
            "src/sungrow_modbus/hybrid_inverter/layout.py; if they answer there, it "
            "belongs in transport capability gating instead."
        )
    if finding.advice is Advice.NOT_NARROWED:
        # layout.py takes an exact register; offering it a fifteen-register
        # range would be offering it a guess out of fifteen.
        return (
            "Narrowing ran out of its budget here, so this range is not yet an "
            "answer -- it names no single register. Aim a full run at just this "
            "block to finish it: blocks.py <host> -r "
            f"{finding.space}:{min(finding.addresses)}:{len(finding.addresses)} "
            "--narrow-budget 0"
        )
    if finding.advice is Advice.NOT_EVIDENCE:
        return (
            "This failed by timing out or by a busy answer rather than by "
            "refusing. Neither tells a silent inverter from an answer lost or "
            "deferred on the way, so it is not "
            "evidence about the register -- do not add it to "
            "src/sungrow_modbus/hybrid_inverter/layout.py. Re-read these "
            "registers from a link that fails fast."
        )
    if finding.advice is Advice.ALREADY_ISOLATED:
        # A refusal `layout.py` already isolates is the isolation working,
        # not a recommendation to add it again.
        return (
            "Read directly from the inverter and refused outright, so this is "
            "the device. It is **already isolated** in "
            "src/sungrow_modbus/hybrid_inverter/layout.py, which is why it cost only "
            "its own field(s) rather than its whole tier -- nothing to do, and worth "
            "adding to doc/compatibility.md as another machine that refuses it."
        )
    return (
        "Read directly from the inverter and refused outright, so this is the "
        "device refusing. Add the field(s) these belong to to "
        "src/sungrow_modbus/hybrid_inverter/layout.py and quote the block read test "
        "above -- that module is only ever added to from a measurement, and "
        "this is the measurement."
    )


def _summary_actions(result: Outcome, echo) -> None:
    """Say what to do about what was measured, with the evidence beside it."""
    shared_steps = next_steps(result.document)
    if shared_steps:
        echo("  Shared next steps")
        for number, step in enumerate(shared_steps, 1):
            echo(f"  {number}. {step.title}: {step.detail}")
        echo("")

    actions = []
    outcome = result.block_outcome
    through_module = (
        result.transport is not None and claim_of(result.transport.verdict) != "direct"
    )
    for finding in (
        block_test.findings(outcome, through_module=through_module)
        if outcome is not None
        else []
    ):
        actions.append(
            f"{finding.component}: {finding.space} register {finding.registers} "
            f"{finding.outcome} ({finding.detail}). " + _advice(finding)
        )
    if outcome is not None and outcome.intermittent and not outcome.failing:
        actions.append(
            "Some blocks answered only sometimes, which is contention rather "
            "than a fault. Re-run with nothing else polling the inverter "
            "before reading anything into it."
        )
    if result.code == 1:
        actions.append(
            "Nothing was read from this device: not one value, not one raw "
            "address. That is the link, not the inverter -- check that the "
            "address still answers and nothing else holds the connection, "
            "then run again. The file written for it is not worth sending."
        )
    if result.code == 3:
        actions.append(
            "Something the filename claims did not read, so the name "
            "under-claims what this device is. Worth a second run."
        )
    if result.code == 4:
        actions.append(
            "The reported transport still contradicts the measurement. A "
            "document is read by comparing it with others, so this one should "
            "not be published until that is settled."
        )
    if not actions:
        return
    echo("  What to do about it")
    for number, action in enumerate(actions, 1):
        # Wrapped, because this block is written to be pasted into an issue
        # or a commit message, and a 300-column line survives neither.
        lines = textwrap.wrap(action, width=68)
        echo(f"  {number}  {lines[0]}")
        for line in lines[1:]:
            echo(f"     {line}")
    echo("")


def _worst(codes: list[int]) -> int:
    """Return the worst code by the table's order, not by arithmetic."""
    return max(codes, key=SEVERITY.index) if codes else 1
