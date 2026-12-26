"""A Sungrow iHomeManager or Logger at unit 247: read it, write its document.

A microinverter, read raw at unit 1 into a document of its own, goes the same
way: its package (`sungrow_modbus.micro_inverter`) has the same shape.

Both answer at unit 247 in the same protocol family, so one reader serves
both, handed the device's package (`sungrow_modbus.ihomemanager` by default,
or `sungrow_modbus.logger`): its bands, its section and its document.

Found by `probe.identify`, which falls back to input 8000 on unit 247 where
no inverter unit answers. Few iHomeManagers have been read and no Logger, so
this reads every register the device's document defines and then the
gaps between them, bounded by `dump.BUDGET`, and publishes the words raw
beside the decoded readings: what the documents leave out is found there.

Either answers Modbus TCP on 502-504, or Modbus inside TLS on 516: a
current Logger1000 opens only 516, with TLS, from firmware P044 (Sungrow's
manual Ver129). `async_identify_tls` finds one there.

Two things the document imposes:

- **Each port takes one TCP connection.** This holds one for the whole read
  and closes it, so whatever else uses that port is shut out meanwhile.
  Whether that holds is measured, not assumed: before closing, an
  iHomeManager's read asks each plain port once more on a second
  connection (`async_second_connection`).
- **It has no documented serial**, so any text in a gap is masked and
  recorded only as a stand-in (`ihomemanager.masked_text`).

Read-only, like everything in this folder: function codes 3 and 4.
"""

from __future__ import annotations

from datetime import UTC, datetime
import json
from pathlib import Path
from typing import Any, NamedTuple

from modbus_connection import (
    ModbusConnectionError,
    ModbusExceptionError,
    ModbusTcpParams,
    ModbusTimeoutError,
    ModbusTlsParams,
)
from modbus_connection.tmodbus import ModbusConnection
from probe_asking import ADDRESS_HIDDEN

from sungrow_modbus import dump as register_dump, ihomemanager, logger, micro_inverter
from sungrow_modbus.addresses import IHOMEMANAGER_TYPE
from sungrow_modbus.diagnosis import word_reader
from sungrow_modbus.discovery import async_identify_unit_247

#: Where a Logger or an iHomeManager serves Modbus inside TLS.
TLS_PORT = 516


class Found(NamedTuple):
    """A device at unit 247 that answered, where, and what it called itself."""

    host: str
    port: int
    model: str
    kind: str = "ihomemanager"
    tls: bool = False


#: The library package for each kind `Found` can carry.
PACKAGES: dict[str, Any] = {
    "ihomemanager": ihomemanager,
    "logger": logger,
    "micro_inverter": micro_inverter,
}


def params(host: str, port: int, *, tls: bool) -> ModbusTcpParams | ModbusTlsParams:
    """Return the link: plain Modbus TCP, or Modbus inside TLS, unverified.

    Unverified as for a wallbox: the certificate is Sungrow's own, and what
    is read is checked by the type code, not by the certificate.
    """
    if tls:
        return ModbusTlsParams(host=host, port=port, verify=False, check_hostname=False)
    return ModbusTcpParams(host=host, port=port)


async def async_identify_tls(host: str, timeout: float = 6.0) -> Found | None:
    """Return the Logger or iHomeManager answering unit 247 over TLS, or None.

    The same one read of input 8000 as on 502, through TLS on 516. A WiNet-S
    on 516 answers no type code there and comes back None.
    """

    def connect(_params: object, timeout: float) -> ModbusConnection:
        return ModbusConnection(params(host, TLS_PORT, tls=True), timeout=timeout)

    who = await async_identify_unit_247(
        host, TLS_PORT, timeout=timeout, connection_factory=connect
    )
    if who is None or who.kind not in PACKAGES:
        return None
    return Found(host, TLS_PORT, who.model or who.kind, who.kind, tls=True)


#: What one more connection to a port came back with. Three-valued, because
#: a timeout is not a refusal: a port that took the connection and never
#: answered may only have been slow.
ANSWERED = "answered"
REFUSED = "refused"
NO_ANSWER = "no answer"


async def _ask_type_code(connection: Any) -> str:
    """Read input 8000 once through `connection`: answered, refused or no answer.

    A Modbus exception is an answer: the connection was taken.
    """
    space, start, count = IHOMEMANAGER_TYPE
    unit = connection.for_unit(ihomemanager.UNIT)
    read = (
        unit.read_holding_registers if space == "holding" else unit.read_input_registers
    )
    try:
        await read(start, count)
    except ModbusExceptionError:
        return ANSWERED
    except ModbusTimeoutError:  # before OSError: it is one
        return NO_ANSWER
    except (ModbusConnectionError, OSError):
        return REFUSED
    return ANSWERED


async def async_second_connection(
    found: Found, held: Any, timeout: float
) -> dict[str, Any]:
    """Ask each port on one more connection, while `held` holds `found.port`.

    Sungrow's V1.0.2 says each port takes one connection; owners report both
    one and several. Per port in `ihomemanager.PORTS`: a fresh connection
    reads input 8000 once and is closed. Then the held connection reads it
    again, which shows whether a second client pushed the first one out.
    Read only.
    """
    ports: dict[str, str] = {}
    for port in ihomemanager.PORTS:
        second = ModbusConnection(params(found.host, port, tls=False), timeout=timeout)
        try:
            ports[str(port)] = await _ask_type_code(second)
        finally:
            await second.close()
    return {
        "held": found.port,
        "ports": ports,
        "held_after": await _ask_type_code(held),
    }


class Reading(NamedTuple):
    """What one diagnosis of an iHomeManager produced."""

    document: dict[str, Any]
    written: Path | None
    code: int


async def async_diagnosis(
    found: Found,
    answers: Any,
    directory: Path,
    echo,
    *,
    address_tail: str,
) -> Reading:
    """Read the device whole, and write its document into `directory`.

    `answers` carries the reporter, the comment and the timeout;
    `address_tail` is the published address, already decided by consent.
    """
    package = PACKAGES[found.kind]
    read_at = datetime.now(UTC).isoformat(timespec="seconds")
    connection = ModbusConnection(
        params(found.host, found.port, tls=found.tls), timeout=answers.timeout
    )
    bands = package.BANDS
    total = register_dump.block_count(bands)
    try:

        def on_block(done: int, _total: int, why: str) -> None:
            echo(f"  {done:>2} of {total}  {why}")

        raw = await register_dump.async_dump(
            word_reader(connection.for_unit(package.UNIT)),
            on_progress=on_block,
            bands=bands,
        )
        second = None
        # Only from a unit that answered: a dead link would time out each port.
        if (
            found.kind == "ihomemanager"
            and not found.tls
            and register_dump.answered(raw)
        ):
            echo("  a second connection to each port")
            second = await async_second_connection(found, connection, answers.timeout)
    finally:
        await connection.close()

    section = package.section(raw, port=found.port)
    del raw
    document = package.document(
        command_line=getattr(answers, "command_line", None)
        or "sungrow_diagnosis.py <host>",
        read_at=read_at,
        user_inputs={
            "reporter": getattr(answers, "reporter", ""),
            "comment": getattr(answers, "comment", ""),
        },
        address_tail=address_tail,
        connection={
            "protocol": "Modbus TCP inside TLS" if found.tls else "Modbus TCP",
            "port": found.port,
            **({"second_connection": second} if second else {}),
        },
        **{package.DOCUMENT: section},
    )
    if not register_dump.answered(section["register_dump"]):
        # Nothing read: the link, not the device. Not written, and exit 1.
        return Reading(document, None, 1)
    directory.mkdir(parents=True, exist_ok=True)
    path = _destination(directory, package.label_for(document), address_tail, read_at)
    path.write_text(json.dumps(document, indent=2) + "\n")
    return Reading(document, path, 0)


def _destination(directory: Path, label: str, tail: str, read_at: str) -> Path:
    """Overwrite a reading from this address; never one from another.

    The rule the inverter diagnosis follows, smaller: there is no stand-in
    serial to tell two iHomeManagers apart, so the address tail does it, and
    where it was withheld a numbered name is used rather than overwrite. Past
    the numbered names, the time of the reading goes into the name, as
    `probe._destination` does: overwriting the last one is still another
    device's reading lost.
    """
    first = directory / f"{label}.json"
    known = bool(tail) and tail != ADDRESS_HIDDEN
    candidates = [first]
    if known:
        candidates.append(directory / f"{label}-{tail.replace('.', '-')}.json")
    candidates += [directory / f"{label}-{number}.json" for number in range(2, 20)]
    for path in candidates:
        if not path.exists():
            return path
        try:
            theirs = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if known and theirs.get("ip_address_last_two_octets") == tail:
            return path
    return directory / f"{label}-{read_at.replace(':', '')}.json"
