"""Finding inverters on a network, without asking the user to know their IP.

Two things make this less trivial than sweeping for open ports.

**An open port 502 is not a Modbus device.** Sweeping the maintainer's own LAN
turned up a RAKwireless gateway that accepts a connection on 502 and echoes
whatever it is sent. Anything that reports open ports as "inverters found"
will hand that to a user as a candidate. So the sweep here only produces
*candidates*, and something has to read a register before any of them is
called an inverter — which the config flow does, because it has Home
Assistant's shared connection to do it with.

**A sweep is a network event, not a query.** Every address probed is an ARP
entry and a SYN. A /24 finishes in about a second; a /16 takes minutes and
floods the segment. So the size is capped and the caller has to raise the cap
deliberately rather than discover it by waiting.

Nothing here imports Home Assistant, so both sides can use it. The Modbus
connections it opens are `async_identify`'s and `async_identify_unit_247`'s,
for a caller with none to share; a caller that holds the link asks
`async_identify_unit_247_on`.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
import contextlib
import ipaddress
import socket
from typing import Any, NamedTuple, cast

from modbus_connection import ModbusError, ModbusTcpParams
from modbus_connection.tmodbus import ModbusConnection

from .addresses import IHOMEMANAGER_PROTOCOL, IHOMEMANAGER_TYPE, field_address
from .identity import MICRO_INVERTER, STRING_INVERTER, inverter_kind, inverter_model
from .ihomemanager.registers import TYPE_CODE as IHOMEMANAGER_TYPE_CODE
from .logger.registers import MODELS as LOGGER_MODELS
from .model import words_text

#: Sweeping more than this many addresses at once is almost always a mistake —
#: a mistyped prefix rather than an intent. A /24 is 254 hosts.
MAX_HOSTS = 1024

#: Open sockets at a time. High enough that a quiet /24 takes two rounds,
#: low enough not to exhaust file descriptors on a small system.
CONCURRENCY = 128

#: Per-address connect timeout. A device on the same segment answers in
#: milliseconds, but TCP sends a lost first packet again only after a second:
#: at 1 s a sweep over WiFi lost devices that were there, whole runs of them.
TIMEOUT = 2.5

DEFAULT_PORT = 502


#: Unit ids tried when looking for an inverter at an address, in order.
#:
#: 1 first, because it is what Sungrow's app and manual assume and what all
#: but one measured machine uses. Then 2, measured on 2026-09-09 at a house
#: with two inverters: the second answers on unit **2** at its own LAN port
#: and times out on 1, because a cluster slave's own device address is 2.
#: Then 3 to 5, which the specification allows for further slaves and which
#: nothing has been measured on.
#:
#: Only inverter-shaped units: a battery at 200 and a wallbox at 3 are found
#: behind an endpoint that has already answered. The config flow and the
#: diagnosis's `identify()` both sweep this list.
IDENTIFY_UNITS: tuple[int, ...] = (1, 2, 3, 4, 5)
IHOMEMANAGER_UNIT = 247

#: Where a microinverter answers: unit 1 (`micro_inverter.UNIT`).
MICRO_UNIT = 1

#: The kind of an endpoint that answers a type code at input 8000 on unit
#: 247 that is neither the iHomeManager's 0x072A nor a Logger's documented
#: code (`LOGGER_MODELS`): something answers there that nothing here can name.
UNIT_247_DEVICE = "unit247"

#: The kind of a Logger at unit 247, named by its type code (`LOGGER_MODELS`).
LOGGER = "logger"


class Identity(NamedTuple):
    """Identity reported by a Sungrow endpoint."""

    serial: str | None
    device_type_code: int | None
    model: str | None
    error: str | None = None
    unit: int | None = None
    kind: str | None = None


class NetworkTooLarge(ValueError):
    """Raised when a sweep would probe more addresses than MAX_HOSTS."""

    def __init__(self, network: str, hosts: int, limit: int) -> None:
        """Say what was asked for and what the limit is."""
        super().__init__(
            f"{network} holds {hosts} addresses, over the limit of {limit}"
        )
        self.network = network
        self.hosts = hosts
        self.limit = limit


def host_count(network: ipaddress.IPv4Network | ipaddress.IPv6Network) -> int:
    """Return how many usable addresses a network holds, without listing them."""
    if network.num_addresses <= 2:
        # A /31 or /32: no network and broadcast address to set aside.
        return network.num_addresses
    return network.num_addresses - 2


def hosts_in(network: str, *, limit: int = MAX_HOSTS) -> list[str]:
    """Return every usable address in a network, or raise if there are too many.

    The size is checked **arithmetically, before any address is generated**.
    Counting by building the list first works and is a line shorter, but a
    user who types /8 into the search box then waits twenty seconds and
    several gigabytes for the error that was knowable immediately.
    """
    parsed = ipaddress.ip_network(network, strict=False)
    count = host_count(parsed)
    if count > limit:
        raise NetworkTooLarge(str(parsed), count, limit)
    # A /32 has no "hosts" in the iterator's sense, but scanning one address is
    # a perfectly reasonable thing to ask for.
    return [str(host) for host in parsed.hosts()] or [str(parsed.network_address)]


async def async_port_open(host: str, port: int, timeout: float = TIMEOUT) -> bool:
    """Return whether a TCP connection to host:port completes."""
    try:
        connect = asyncio.open_connection(host, port)
        _, writer = await asyncio.wait_for(connect, timeout)
    except (TimeoutError, OSError):
        return False
    writer.close()
    with contextlib.suppress(OSError, asyncio.TimeoutError):
        await writer.wait_closed()
    return True


async def async_sweep(
    network: str,
    *,
    port: int = DEFAULT_PORT,
    concurrency: int = CONCURRENCY,
    timeout: float = TIMEOUT,
    limit: int = MAX_HOSTS,
    on_progress: Callable[[int, int], None] | None = None,
) -> list[str]:
    """Return the addresses in `network` with `port` open.

    Candidates, not inverters. The caller reads a register to decide.

    `on_progress(done, total)` is called as each address is settled, so a
    caller can show a bar. A `/24` at the default concurrency is quick, but
    the timeout is what a sweep spends most of its time on -- every address
    with nothing listening costs the full `timeout` -- so a sweep of a quiet
    network is exactly the case where somebody wonders whether it has hung.
    Plain callback rather than anything cleverer: this package has no Home
    Assistant in it and no event loop of its own to hook into.
    """
    addresses = hosts_in(network, limit=limit)
    semaphore = asyncio.Semaphore(concurrency)
    total = len(addresses)
    settled = 0

    async def check(host: str) -> str | None:
        nonlocal settled
        async with semaphore:
            open_port = await async_port_open(host, port, timeout)
        settled += 1
        if on_progress is not None:
            on_progress(settled, total)
        return host if open_port else None

    found = await asyncio.gather(*(check(host) for host in addresses))
    return [host for host in found if host is not None]


async def async_hostname(host: str, timeout: float = TIMEOUT) -> str | None:
    """Return the reverse-DNS name for an address, or None.

    Worth doing even though it often fails: on a home network the router is
    usually the DNS server and does serve PTR records — a Fritz!Box answers
    `<name>.fritz.box` — so a list of bare addresses becomes a list of names
    the user recognises. Where there is no PTR record this returns None and
    the caller shows the address, which is no worse than not having tried.
    """
    loop = asyncio.get_running_loop()
    try:
        name, _ = await asyncio.wait_for(
            loop.getnameinfo((host, 0), socket.NI_NAMEREQD), timeout
        )
    except (TimeoutError, OSError):
        return None
    return None if name == host else name


async def async_identify(
    host: str,
    port: int = DEFAULT_PORT,
    *,
    timeout: float = 5,
    connection_factory: Callable[..., Any] = ModbusConnection,
) -> Identity:
    """Identify the first inverter-like unit answering at an endpoint."""
    connection = connection_factory(
        ModbusTcpParams(host=host, port=port), timeout=timeout
    )
    try:
        first_error: str | None = None
        serial_address = field_address("serial_number")
        type_address = field_address("device_type_code")
        for unit_id in IDENTIFY_UNITS:
            unit = connection.for_unit(unit_id)
            try:
                values = await _read_words(unit, serial_address)
            except (ModbusError, TimeoutError, OSError) as err:
                if first_error is None:
                    first_error = type(err).__name__
                continue
            serial = words_text(values).strip()
            if not serial:
                if unit_id == MICRO_UNIT and (
                    micro := await async_identify_micro_on(unit)
                ):
                    return micro
                return Identity(
                    None,
                    None,
                    None,
                    "answered, but reported no serial",
                    unit_id,
                )
            try:
                device_type = await _read_words(unit, type_address)
            except (ModbusError, TimeoutError, OSError):
                return Identity(serial, None, None, None, unit_id)
            code = int(device_type[0])
            # Only an SG is named: the config flow reads no kind, and None
            # has always meant a hybrid or an unmapped model.
            kind = STRING_INVERTER if inverter_kind(code) == STRING_INVERTER else None
            return Identity(serial, code, inverter_model(code), None, unit_id, kind)

        # A microinverter refuses or ignores 4990 (nobody has reported it
        # there): asked by its own identity before unit 247.
        micro = await async_identify_micro_on(connection.for_unit(MICRO_UNIT))
        if micro is not None:
            return micro
        manager = await _identify_ihomemanager(connection)
        if manager is not None:
            return manager
        tried = ", ".join(str(unit_id) for unit_id in IDENTIFY_UNITS)
        return Identity(None, None, None, f"no serial at unit {tried} ({first_error})")
    finally:
        await connection.close()


async def async_identify_micro_on(unit: Any) -> Identity | None:
    """Ask a unit whether it is a Sungrow microinverter, or None.

    Its model text at input 2516 has to be one in `micro_inverter.MODELS`,
    so no other device is taken for one; then its serial at 5378, which names
    the entry. A model with no serial comes back with the error the hybrid's
    empty serial gives. A failed read is no answer: None, never a refusal.
    """
    from .micro_inverter.registers import (
        MODEL_ADDRESS,
        MODEL_COUNT,
        SERIAL_ADDRESS,
        SERIAL_COUNT,
        model_of,
    )

    try:
        words = await _read_words(unit, ("input", MODEL_ADDRESS, MODEL_COUNT))
    except (ModbusError, TimeoutError, OSError):
        return None
    if (model := model_of(words_text(words))) is None:
        return None
    try:
        serial_words = await _read_words(unit, ("input", SERIAL_ADDRESS, SERIAL_COUNT))
    except (ModbusError, TimeoutError, OSError):
        return None
    serial = words_text(serial_words).strip() or None
    return Identity(
        serial,
        None,
        model,
        None if serial else "answered, but reported no serial",
        MICRO_UNIT,
        MICRO_INVERTER,
    )


async def async_identify_unit_247(
    host: str,
    port: int = DEFAULT_PORT,
    *,
    timeout: float = 5,
    connection_factory: Callable[..., Any] = ModbusConnection,
) -> Identity | None:
    """Ask unit 247 alone what it is: an iHomeManager, a Logger, or nothing.

    For an endpoint already known to front an inverter, where `async_identify`
    stops at the inverter. A Logger gives its inverters units of their own on
    its endpoint and answers at 247 itself, so this is how it is found there.
    One read where nothing answers.
    """
    connection = connection_factory(
        ModbusTcpParams(host=host, port=port), timeout=timeout
    )
    try:
        return await _identify_ihomemanager(connection)
    finally:
        await connection.close()


async def _read_words(unit: Any, address: tuple[str, int, int]) -> list[int]:
    """Read one mapped field through the appropriate Modbus table."""
    space, register, count = address
    reader = (
        unit.read_holding_registers if space == "holding" else unit.read_input_registers
    )
    return cast("list[int]", await reader(register, count))


async def _identify_ihomemanager(connection: Any) -> Identity | None:
    """Return what answers a type code at input 8000 on unit 247, or None.

    An iHomeManager only when the code is its documented 0x072A; any other
    code is `UNIT_247_DEVICE`, so a Logger is never read as one.
    """
    return await async_identify_unit_247_on(connection.for_unit(IHOMEMANAGER_UNIT))


async def async_identify_unit_247_on(unit: Any) -> Identity | None:
    """Ask a unit 247 the caller already holds what it is, or None.

    The same reads as `async_identify_unit_247`, for a caller that owns the
    link -- Home Assistant shares one connection per endpoint, and opening a
    second would cost an iHomeManager its one session per port. A failed read
    is no answer, never a refusal: None either way.
    """
    try:
        space, start, count = IHOMEMANAGER_TYPE
        values = await _read_words(unit, (space, start, count))
    except (ModbusError, TimeoutError, OSError):
        return None
    if not values or int(values[0]) in (0, 0xFFFF):
        return None
    code = int(values[0])
    if (named := LOGGER_MODELS.get(code)) is not None:
        return Identity(None, code, f"a {named}", None, IHOMEMANAGER_UNIT, LOGGER)
    if code != IHOMEMANAGER_TYPE_CODE:
        return Identity(
            None,
            code,
            f"a device at unit {IHOMEMANAGER_UNIT}, type code 0x{code:04X}",
            None,
            IHOMEMANAGER_UNIT,
            UNIT_247_DEVICE,
        )
    try:
        space, start, count = IHOMEMANAGER_PROTOCOL
        raw = await _read_words(unit, (space, start, count))
    except (ModbusError, TimeoutError, OSError):
        return Identity(
            None, code, "iHomeManager", None, IHOMEMANAGER_UNIT, "ihomemanager"
        )
    # Low word first, as the map reads it: "AW0" arrives as 0x3000 0x4157.
    protocol = words_text(reversed(raw), "utf-8").strip()
    model = "iHomeManager" if not protocol else f"iHomeManager (protocol {protocol})"
    return Identity(None, code, model, None, IHOMEMANAGER_UNIT, "ihomemanager")


def network_of(address: str, prefix: int) -> str:
    """Return the network an interface address belongs to, as a CIDR string."""
    interface = ipaddress.ip_interface(f"{address}/{prefix}")
    return str(interface.network)
