"""The diagnosis of a device that is no hybrid: a wallbox, a manager, an SG."""

from __future__ import annotations

import argparse
import contextlib
import sys

import diagnosis_finding
import diagnosis_replay
import diagnosis_summary
import ihomemanager_direct
import probe
import probe_asking
import probe_link
import string_inverter_direct
import wallbox_direct

from sungrow_modbus import dump as register_dump, string_inverter
from sungrow_modbus.discovery import async_identify_unit_247
from sungrow_modbus.document_privacy import address_tail


def _ask_consent(host: str, args) -> tuple[str, str, str]:
    """Ask a device read by its own map the three questions it needs.

    Whether the address tail may be published, who reports it and a comment,
    each skipped where `--address`, `--reporter` or `--comment` answers it. A
    wallbox, an iHomeManager, a Logger and an SG have no battery, proxy or
    second inverter of their own to ask about.
    """
    with contextlib.redirect_stdout(sys.stderr):
        consent = args.address or probe_asking._ask_address(host)
        reporter = (
            args.reporter
            if args.reporter is not None
            else probe_asking._ask(
                "Who is reporting this, to credit and to ask (blank for anonymous)",
                "anonymous",
            )
        )
        comment = (
            args.comment
            if args.comment is not None
            else probe_asking._ask("Anything else worth recording (blank to skip)")
        )
    return consent, reporter, comment


async def _diagnosis_wallbox(found: wallbox_direct.Found, args, echo) -> int:
    """Ask the three questions a wallbox needs, read it, and say what was written.

    Fewer than an inverter's: transport is measured (it is this address), and
    a wallbox has no battery, proxy or second inverter to ask about. The
    address and the reporter are consent, and asked as they are for an
    inverter -- unless `--address`, `--reporter` and `--comment` answer them.
    """
    echo("-" * 72)
    echo(f"Wallbox at {found.host}:{wallbox_direct.PORT}, a {found.model}")
    echo("-" * 72)
    consent, reporter, comment = _ask_consent(found.host, args)
    tail = address_tail(found.host, consent == "two_octets")
    answers = argparse.Namespace(
        timeout=args.timeout,
        reporter=reporter,
        comment=comment,
        network_names=await diagnosis_finding._network_names(found.host, []),
    )
    # A wallbox is asked three of the questions, so its line carries three.
    answers.command_line = diagnosis_replay.replay_command(
        argparse.Namespace(address=consent, reporter=reporter, comment=comment)
    )
    diagnosis_replay._echo_replay(
        echo,
        diagnosis_replay.replay_command(
            argparse.Namespace(address=consent, reporter=reporter, comment=comment),
            host=found.host,
        ),
    )
    directory, _private = diagnosis_replay._workspace()
    echo("  reading over TLS, unit 248, every read on a data point's start")
    try:
        reading = await wallbox_direct.async_diagnosis(
            found,
            answers,
            directory,
            echo,
            address_tail=tail,
        )
    except (OSError, RuntimeError, probe.ModbusError) as error:
        echo(f"  {found.host}:{wallbox_direct.PORT} failed: {error}")
        return 1
    section = reading.document["wallbox"]
    answered = register_dump.answered(section["register_dump"])
    echo("")
    echo(f"  read  readings         {len(section['readings'])}")
    echo(f"  read  raw addresses    {answered} answered")
    if reading.written is None:
        echo("  Nothing was read from the wallbox -- the link, not the device.")
    else:
        echo(f"  Wrote\n        {reading.written}\n          send this")
    echo("")
    return reading.code


async def _find_loggers_behind(results: list[diagnosis_summary.Outcome], echo) -> None:
    """Ask unit 247 behind every inverter its owner said a Logger fronts.

    A Logger gives its inverters units of their own on its endpoint, so
    `identify` stops at the inverter and never sees it. One read each, and
    only where the owner answered `logger` for the transport.
    """
    for result in results:
        if result.reported_transport != "logger":
            continue
        host, port = result.found.host, result.found.port
        if any(manager.host == host for manager in diagnosis_finding._MANAGERS):
            continue
        who = await async_identify_unit_247(
            host, port, connection_factory=probe_link.open_link
        )
        if who is None or who.kind != "logger":
            echo(f"  {host}:{port}  no Logger answered at unit 247")
            continue
        echo(f"  {host}:{port}  {probe.described(who)}, read after the inverter")
        diagnosis_finding._MANAGERS.append(
            ihomemanager_direct.Found(
                host, port, who.model, "logger", tls=port == probe_link.TLS_PORT
            )
        )


async def _diagnosis_ihomemanager(found: ihomemanager_direct.Found, args, echo) -> int:
    """Ask the three questions (`_ask_consent`), read the device at its unit."""
    echo("-" * 72)
    title = {"logger": "Logger", "micro_inverter": "Microinverter"}.get(
        found.kind, "iHomeManager"
    )
    unit = ihomemanager_direct.PACKAGES[found.kind].UNIT
    echo(f"{title} at {found.host}:{found.port}, unit {unit}, {found.model}")
    echo("-" * 72)
    consent, reporter, comment = _ask_consent(found.host, args)
    tail = address_tail(found.host, consent == "two_octets")
    # The port goes in: an iHomeManager answers on 502, 503 or 504, and a
    # replay on the default would ask the wrong one.
    asked = argparse.Namespace(
        port=found.port,
        timeout=args.timeout,
        address=consent,
        reporter=reporter,
        comment=comment,
    )
    answers = argparse.Namespace(
        timeout=args.timeout,
        reporter=reporter,
        comment=comment,
        command_line=diagnosis_replay.replay_command(asked),
    )
    diagnosis_replay._echo_replay(
        echo, diagnosis_replay.replay_command(asked, host=found.host)
    )
    directory, _private = diagnosis_replay._workspace()
    if found.kind == "logger":
        echo("  reading its identity, then the rest of its 8000 block raw;")
    elif found.kind == "micro_inverter":
        echo("  reading where owners found values, then the ranges around them, raw;")
        echo("  its serial is masked, and any other text that could be one")
    else:
        echo("  reading every documented register, then the gaps between them;")
    echo("  this port takes one connection, so nothing else can use it meanwhile")
    try:
        reading = await ihomemanager_direct.async_diagnosis(
            found, answers, directory, echo, address_tail=tail
        )
    except (OSError, RuntimeError, probe.ModbusError) as error:
        echo(f"  {found.host}:{found.port} failed: {error}")
        return 1
    section = reading.document[ihomemanager_direct.PACKAGES[found.kind].DOCUMENT]
    echo("")
    echo(f"  read  readings         {len(section['readings'])}")
    answered = register_dump.answered(section["register_dump"])
    echo(f"  read  raw addresses    {answered} answered")
    if section["masked_text"]:
        echo(
            f"  masked {len(section['masked_text'])} run(s) of text outside the"
            " documented strings, published only as stand-ins"
        )
    if reading.written is None:
        echo(f"  Nothing was read from the {title} -- the link, not the device.")
    else:
        echo(f"  Wrote\n        {reading.written}\n          send this")
    echo("")
    return reading.code


async def _diagnosis_string_inverter(
    found: string_inverter_direct.Found, args, echo
) -> int:
    """Ask the three questions (`_ask_consent`), read the SG by its own map.

    Nothing here writes to an SG, so no other question applies.
    """
    echo("-" * 72)
    where = f"{found.host}:{found.port}, unit {found.unit}"
    echo(f"String inverter at {where}, a {found.model}")
    echo("-" * 72)
    consent, reporter, comment = _ask_consent(found.host, args)
    tail = address_tail(found.host, consent == "two_octets")
    asked = argparse.Namespace(
        port=found.port,
        timeout=args.timeout,
        address=consent,
        reporter=reporter,
        comment=comment,
    )
    answers = argparse.Namespace(
        timeout=args.timeout,
        reporter=reporter,
        comment=comment,
        command_line=diagnosis_replay.replay_command(asked),
    )
    diagnosis_replay._echo_replay(
        echo, diagnosis_replay.replay_command(asked, host=found.host)
    )
    directory, _private = diagnosis_replay._workspace()
    echo("  reading the SG map raw: identity, PV, AC, meter, trackers, settings;")
    echo("  read only, nothing is written")
    try:
        reading = await string_inverter_direct.async_diagnosis(
            found, answers, directory, echo, address_tail=tail
        )
    except (OSError, RuntimeError, probe.ModbusError) as error:
        echo(f"  {found.host}:{found.port} failed: {error}")
        return 1
    section = reading.document[string_inverter.DOCUMENT]
    echo("")
    echo(f"  read  readings         {len(section['readings'])}")
    answered = register_dump.answered(section["register_dump"])
    echo(f"  read  raw addresses    {answered} answered")
    if reading.written is None:
        echo("  Nothing was read from the inverter -- the link, not the device.")
    else:
        echo(f"  Wrote\n        {reading.written}\n          send this")
    echo("")
    return reading.code
