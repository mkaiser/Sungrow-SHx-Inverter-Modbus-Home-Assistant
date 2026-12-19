"""The link the diagnosis scripts read over: opening it, its drops, its retries."""

from __future__ import annotations

import asyncio
import contextlib
import logging

from modbus_connection import ModbusTcpParams, ModbusTlsParams
from modbus_connection.tmodbus import ModbusConnection

from sungrow_modbus import async_read_retrying

#: Where a WiNet-S, a wallbox and a Logger serve Modbus inside TLS.
TLS_PORT = 516


def link_params(host: str, port: int) -> ModbusTcpParams | ModbusTlsParams:
    """Return the link to an endpoint: inside TLS on 516, plain on any other port.

    The port decides, so every path that carries one -- the capability test's
    restore command above all -- reaches the device the way the run did, with
    no second flag to lose. Unverified: the certificate is Sungrow's own, its
    key on every unit, or one the owner imported; what answers is checked by
    its serial and type code (wiki: device-winet-s, Port 516).
    """
    if port == TLS_PORT:
        return ModbusTlsParams(host=host, port=port, verify=False, check_hostname=False)
    return ModbusTcpParams(host=host, port=port)


def open_link(params: ModbusTcpParams, *, timeout: float) -> ModbusConnection:
    """Open what the library asks for, inside TLS where the port says so.

    The `connection_factory` for `sungrow_modbus.discovery`, which builds
    plain parameters for any port.
    """
    return ModbusConnection(link_params(params.host, params.port), timeout=timeout)


async def _tcp_open(host: str, port: int, timeout: float) -> bool:
    """Return True if a TCP connection to host:port completes."""
    try:
        fut = asyncio.open_connection(host, port)
        _, writer = await asyncio.wait_for(fut, timeout)
        writer.close()
        with contextlib.suppress(Exception):
            await writer.wait_closed()
        return True
    except (OSError, TimeoutError):
        return False


class LinkDrops(logging.Handler):
    """Count the Modbus backend's reconnects instead of printing each one.

    `tmodbus` logs every connection the inverter drops, at ERROR, and re-opens
    it by itself -- so with no logging configured those lines reach the
    terminal through Python's last-resort handler, in the middle of a progress
    bar. The diagnosis and the capability test already tolerate and retry each
    drop; the count goes into the document and one line at the end.
    """

    def __init__(self) -> None:
        """Start at no drops, not yet attached to the backend's logger."""
        super().__init__()
        self.count = 0
        self.installed = False

    def emit(self, record: logging.LogRecord) -> None:
        """Count a lost or closed connection; ignore the opens."""
        message = record.getMessage()
        if "connection lost" in message or "closed by remote host" in message:
            self.count += 1


#: One counter for the whole process: the diagnosis and the capability test it
#: starts share the link, and the document records what the diagnosis's part saw.
LINK_DROPS = LinkDrops()


def count_link_drops() -> LinkDrops:
    """Keep the backend's connection log off the terminal, and count drops."""
    if not LINK_DROPS.installed:
        backend = logging.getLogger("tmodbus")
        backend.addHandler(LINK_DROPS)
        backend.propagate = False
        LINK_DROPS.installed = True
    return LINK_DROPS


def with_link_drops(connection: dict[str, object]) -> dict[str, object]:
    """Add the drops counted so far, when they were counted.

    Only where `count_link_drops` is installed, so a document says "none" only
    when somebody was counting.
    """
    if not LINK_DROPS.installed:
        return connection
    return {**connection, "link_drops": LINK_DROPS.count}


def link_drops_sentence(count: int, what: str) -> str:
    """Return the one line about dropped connections, or "" for none.

    Another client polling is the usual cause, not the only one: an owner
    reported twelve drops on an SH10RT's own LAN port with nothing else
    polling (#786).
    """
    if not count:
        return ""
    return (
        f"The device dropped the connection {count} time(s); each was "
        f"re-opened and the {what} carried on. Usually another client is "
        "polling it -- stop Home Assistant for a cleaner run. If nothing else "
        "was, the device's port drops by itself."
    )


#: Attempts for a read whose loss changes the *filename*: the serial, the
#: device type code, the output type and the 6100 transport signal. A busy
#: inverter beat three attempts repeatedly on one measured machine, and each
#: time the published name quietly lost a part -- its hash, its phase word, or
#: worse, it gained a `winet` it had not earned. More attempts, spread wider,
#: because the collision is a moment and not a state.
IDENTITY_ATTEMPTS = 6


#: How many words a presence probe reads -- "does anything answer at this unit"
#: -- whatever the register's own width. Enough to tell an answer from a
#: refusal, and the count every published document was read with.
PRESENCE_WORDS = 2


def _reader(unit, space: str):
    """Return the unit's read function for one register table."""
    if space == "holding":
        return unit.read_holding_registers
    return unit.read_input_registers


_async_read_retrying = async_read_retrying
