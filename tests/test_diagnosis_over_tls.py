"""The standalone diagnosis and its capability test inside TLS on port 516.

A WiNet-S may come with 502 off and serve the inverter on 516 alone (wiki:
device-winet-s, Port 516). The endpoint here is a real TLS server speaking
Modbus on the loopback, so the handshake, the reconnect after a dropped
session and the restore's retries are the ones a house gets.
"""

from __future__ import annotations

import argparse
import asyncio
from collections.abc import AsyncIterator
import contextlib
import json
from pathlib import Path
import ssl
import struct
import subprocess
import sys
from types import SimpleNamespace

from modbus_connection import ModbusError, ModbusTcpParams, ModbusTlsParams
from modbus_connection.mock import MockModbusUnit
import pytest

SCRIPTS = (
    Path(__file__).resolve().parents[1] / "device-diagnosis" / "scripts" / "python"
)
sys.path.insert(0, str(SCRIPTS))

import blocks  # noqa: E402
import diagnosis_finding  # noqa: E402
import ihomemanager_direct  # noqa: E402
import probe  # noqa: E402
import probe_asking  # noqa: E402
import probe_link  # noqa: E402
import sungrow_capability_test as cli  # noqa: E402
import wallbox_direct  # noqa: E402

HOST = "127.0.0.1"


class TlsInverter:
    """Serve a mock unit's registers inside TLS, and hang up when told to."""

    def __init__(self, unit: MockModbusUnit) -> None:
        """Serve `unit`; nothing is dropped until a test says so."""
        self.unit = unit
        self.port = 0
        self.sessions = 0
        self.writes: list[tuple[int, list[int]]] = []
        #: Which writes (counted from 1) end the session: "before" loses the
        #: write, "after" lands it and loses the answer.
        self.drop: dict[int, str] = {}

    async def serve(
        self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter
    ) -> None:
        """Answer one session's requests until it ends."""
        self.sessions += 1
        with contextlib.suppress(asyncio.IncompleteReadError, OSError):
            while True:
                head = await reader.readexactly(7)
                transaction, _protocol, length, unit_id = struct.unpack(">HHHB", head)
                pdu = await reader.readexactly(length - 1)
                answer = await self._answer(unit_id, pdu)
                if answer is None:
                    break
                writer.write(
                    struct.pack(">HHHB", transaction, 0, len(answer) + 1, unit_id)
                    + answer
                )
                await writer.drain()
        writer.close()

    async def _answer(self, unit_id: int, pdu: bytes) -> bytes | None:
        code = pdu[0]
        if unit_id != 1:
            return bytes((code | 0x80, 0x02))
        address, value = struct.unpack(">HH", pdu[1:5])
        if code in (3, 4):
            read = (
                self.unit.read_holding_registers
                if code == 3
                else self.unit.read_input_registers
            )
            try:
                words = await read(address, value)
            except ModbusError:
                return bytes((code | 0x80, 0x02))
            return struct.pack(f">BB{value}H", code, 2 * value, *words)
        words = (
            [value]
            if code == 6
            else list(struct.unpack(f">{value}H", pdu[6 : 6 + 2 * value]))
        )
        self.writes.append((address, words))
        fate = self.drop.get(len(self.writes))
        if fate != "before":
            await self.unit.write_registers(address, words)
        return None if fate else pdu[:5]


@pytest.fixture(scope="module")
def certificate(tmp_path_factory) -> tuple[Path, Path]:
    """Make a self-signed certificate, which nothing here may verify."""
    folder = tmp_path_factory.mktemp("tls")
    cert, key = folder / "cert.pem", folder / "key.pem"
    subprocess.run(
        [
            *("openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes"),
            *("-days", "2", "-subj", "/CN=sun"),
            *("-keyout", str(key), "-out", str(cert)),
        ],
        check=True,
        capture_output=True,
    )
    return cert, key


@pytest.fixture
async def inverter(
    socket_enabled, certificate, monkeypatch, sungrow_unit: MockModbusUnit
) -> AsyncIterator[TlsInverter]:
    """Serve the mock SH inside TLS, on the port the scripts take for 516."""
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(*certificate)
    endpoint = TlsInverter(sungrow_unit)
    server = await asyncio.start_server(endpoint.serve, HOST, 0, ssl=context)
    endpoint.port = server.sockets[0].getsockname()[1]
    monkeypatch.setattr(probe_link, "TLS_PORT", endpoint.port)
    yield endpoint
    server.close()


class _Clock:
    """Advance instead of waiting, yielding so the link can notice a drop."""

    def __init__(self) -> None:
        self.now = 0.0

    def monotonic(self) -> float:
        return self.now

    async def sleep(self, seconds: float) -> None:
        self.now += seconds
        await asyncio.sleep(0.01)


def test_the_port_decides_the_link() -> None:
    """One rule for every path, so the restore command's port is enough."""
    inside = probe_link.link_params("192.0.2.1", 516)
    assert isinstance(inside, ModbusTlsParams)
    assert inside.verify is False
    for port in (502, 503, 5020):
        assert isinstance(probe_link.link_params("192.0.2.1", port), ModbusTcpParams)


def test_no_script_opens_an_inverter_past_the_rule() -> None:
    """A plain link built elsewhere would meet a TLS handshake on 516."""
    own = {"probe_link.py", "ihomemanager_direct.py"}
    assert [
        path.name
        for path in SCRIPTS.glob("*.py")
        if path.name not in own and "ModbusTcpParams" in path.read_text("utf-8")
    ] == []


def test_the_raw_client_refuses_the_tls_port() -> None:
    """It speaks plain frames; a handshake would read as a broken device."""
    with pytest.raises(SystemExit, match="plain Modbus TCP only"):
        blocks.client_for("192.0.2.1", 516, 1, 1.0, 0.0, "raw")


async def test_an_inverter_is_identified_and_read_inside_tls(inverter) -> None:
    who = await probe.identify(HOST, inverter.port)
    assert who.error is None
    assert who.unit == 1
    assert who.serial

    client = blocks.client_for(HOST, inverter.port, 1, 2.0, 0.0)
    try:
        assert await client.read("input", 4989, 10)
    finally:
        await client.close()


def _snapshot(tmp_path: Path) -> Path:
    path = tmp_path / "x-snapshot.json"
    saved = cli.Snapshot(
        taken_at=0.0, values={"battery_min_soc": 10.0, "battery_max_soc": 95.0}
    )
    path.write_text(json.dumps(saved.to_dict()))
    return path


def _restore_args(inverter: TlsInverter, snapshot: Path) -> argparse.Namespace:
    return argparse.Namespace(
        host=HOST,
        port=inverter.port,
        unit=1,
        timeout=2.0,
        dry_run=False,
        restore=str(snapshot),
    )


@pytest.mark.parametrize("fate", ["before", "after"])
async def test_a_restore_inside_tls_survives_a_session_dropped_at_a_write(
    inverter, sungrow_unit, monkeypatch, tmp_path, fate: str
) -> None:
    """The dongle hangs up mid-restore; every setting still ends up back."""
    original = cli.CapabilityTest
    monkeypatch.setattr(
        cli,
        "CapabilityTest",
        lambda *args, **kwargs: original(*args, clock=_Clock(), **kwargs),
    )
    snapshot = _snapshot(tmp_path)
    sungrow_unit.holding[13057] = 800
    sungrow_unit.holding[13058] = 200
    inverter.drop = {1: fate}

    code = await cli._run(_restore_args(inverter, snapshot))

    assert code == cli.RESTORED
    assert sungrow_unit.holding[13057] == 950
    assert sungrow_unit.holding[13058] == 100
    assert inverter.sessions > 1, "the session was dropped and opened again"
    assert not snapshot.exists()


async def test_a_restore_that_never_gets_through_keeps_the_snapshot_and_the_port(
    inverter, sungrow_unit, monkeypatch, tmp_path, capsys
) -> None:
    """Exit 5, and a command that reaches 516 again rather than a dead 502."""
    original = cli.CapabilityTest
    monkeypatch.setattr(
        cli,
        "CapabilityTest",
        lambda *args, **kwargs: original(*args, clock=_Clock(), **kwargs),
    )
    monkeypatch.setattr(cli, "OPENING_BACKOFF", ())
    snapshot = _snapshot(tmp_path)
    sungrow_unit.holding[13057] = 800
    inverter.drop = dict.fromkeys(range(1, 500), "before")

    assert await cli._run(_restore_args(inverter, snapshot)) == 5
    assert snapshot.exists()
    assert f"--port {inverter.port} --unit 1" in cli.interrupted_command(snapshot)
    capsys.readouterr()


def _who(error: str | None) -> probe.Identity:
    if error:
        return probe.Identity(None, None, None, error)
    return probe.Identity("A123456789", 0x0E03, "SH10RT", None, 1)


@pytest.mark.parametrize(
    ("plain", "tls", "expected"),
    [
        ("refused", None, 516),
        (None, None, 502),
        ("timed out", "no serial", 502),
    ],
)
async def test_a_typed_address_falls_back_to_516_only_where_502_found_none(
    monkeypatch, plain: str | None, tls: str | None, expected: int
) -> None:
    asked: list[int] = []

    async def identify(_host, port):
        asked.append(port)
        return _who(tls if port == 516 else plain)

    async def nothing(*_args):
        return None

    async def is_open(*_args):
        return True

    monkeypatch.setattr(probe, "identify", identify)
    monkeypatch.setattr(probe_link, "_tcp_open", is_open)
    monkeypatch.setattr(wallbox_direct, "async_identify", nothing)
    monkeypatch.setattr(ihomemanager_direct, "async_identify_tls", nothing)
    args = SimpleNamespace(host=["192.0.2.9"], port=502, unit=None)

    (found,) = await diagnosis_finding._find(args, lambda *_a: None)

    assert found.port == expected
    assert asked == ([502] if plain is None else [502, 516])


async def test_a_sweep_reads_an_inverter_only_516_serves(monkeypatch) -> None:
    """One dongle with both ports is read on 502, one with 516 alone on 516."""
    hosts = {502: ["192.0.2.1"], 503: [], 516: ["192.0.2.1", "192.0.2.2", "192.0.2.3"]}

    async def sweep(_network, port):
        return hosts[port], 0.1

    async def identify(host, _port):
        return _who("no serial" if host == "192.0.2.3" else None)

    async def nothing(*_args):
        return None

    monkeypatch.setattr(probe, "_sweep_addresses", sweep)
    monkeypatch.setattr(probe, "identify", identify)
    monkeypatch.setattr(
        probe_asking, "_ask_menu", lambda *_a, **_k: "all", raising=False
    )
    monkeypatch.setattr(diagnosis_finding, "_ask_network", lambda _echo: "192.0.2.0/24")
    monkeypatch.setattr(wallbox_direct, "async_identify", nothing)
    monkeypatch.setattr(ihomemanager_direct, "async_identify_tls", nothing)
    args = SimpleNamespace(host=[], port=502, unit=None)

    try:
        found = await diagnosis_finding._find(args, lambda *_a: None)
        assert [(entry.host, entry.port) for entry in found] == [
            ("192.0.2.1", 502),
            ("192.0.2.2", 516),
        ]
        unread = list(diagnosis_finding._UNREADABLE)
        assert unread == [("192.0.2.3", 516)]
    finally:
        diagnosis_finding._UNREADABLE.clear()
