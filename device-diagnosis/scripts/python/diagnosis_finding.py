"""Finding what there is to diagnose: one address, or a network swept.

What a sweep found beside the inverters is module state, read by `run` and the
summary.
"""

from __future__ import annotations

import ipaddress
from typing import NamedTuple

import diagnosis_replay
import ihomemanager_direct
import probe
import probe_asking
import probe_link
import string_inverter_direct
import wallbox_direct

from sungrow_modbus import network_names
from sungrow_modbus.discovery import NetworkTooLarge, async_hostname, hosts_in

#: The ports a sweep looks at, what answering on each one means, and whether
#: what answers is asked who it is as plain Modbus TCP (516 is asked inside
#: TLS, by the readers of the devices that serve it).
#:
#: 502 and 503 are Modbus TCP and get identified. 516 is Modbus TCP **inside
#: TLS** (`probe_link.link_params`), served by several devices. A **WiNet-S** has
#: it beside its 502 or, as Sungrow ships it, instead: its inverter is read
#: there only where 502 found none, because both ports answer and refuse the
#: same registers (measured at bar12), so it is not a way round what a dongle
#: will not forward. A **wallbox with a network
#: connection of its own** has only this, answering as unit 248, and is read:
#: `wallbox_direct.py` finds it by its model name and diagnoses it into a
#: document of its own. A **Logger1000** from firmware P044 opens only this
#: port (Sungrow's manual Ver129), and is read at unit 247 through it
#: (`ihomemanager_direct.async_identify_tls`).
#:
#: 503 is the Logger's port, and one an iHomeManager may answer on at unit
#: 247. Sungrow's V1.0.2 document gives it 502, 503 and 504, **one TCP
#: connection each**, so a port somebody else holds looks closed; whatever
#: answers on 502 or 503 is asked for it, and `--port 504` reaches the third.
#: An iHomeManager is read (`ihomemanager_direct.py`) into a document of its
#: own.
SWEEP_PORTS: tuple[tuple[int, str, bool], ...] = (
    (
        502,
        "an inverter, or the WiNet-S dongle in front of one."
        "\n          Sungrow's default, and where nearly everything answers",
        True,
    ),
    (503, "a Logger1000/3000, or an iHomeManager at unit 247", True),
    (
        516,
        "Modbus over TLS: a wallbox at its own address, a Logger, or a"
        "\n          WiNet-S, read here where 502 finds no inverter",
        False,
    ),
)


class Found(NamedTuple):
    """One device, and what was learned about it before anything was asked."""

    host: str
    port: int
    unit: int
    who: probe.Identity


#: Addresses that answered a port this run did not read, as (host, port).
#:
#: Module level rather than returned, because it is a finding about the
#: *network* and not about any one device -- and `_find` already returns the
#: list of devices to diagnose. A list nobody consumes would be worse than a
#: global here: the summary is the only reader, and this is what it reads.
_UNREADABLE: list[tuple[str, int]] = []

#: Wallboxes answering at their own address, found by `_find`, diagnosed by
#: `run` after the inverters. Module state like `_UNREADABLE`, for the same
#: reason: `_find` returns the inverters, which is what every caller expects.
_WALLBOXES: list[wallbox_direct.Found] = []

#: iHomeManagers found by `_find`, diagnosed by `run` after the wallboxes.
_MANAGERS: list[ihomemanager_direct.Found] = []

#: SG string inverters found by `_find`, diagnosed by `run` by their own map:
#: the hybrid diagnosis, its block test and its capability test never reach one.
_STRING_INVERTERS: list[string_inverter_direct.Found] = []

#: What the run's one mDNS browse heard: `adverts` (None when no browse ran)
#: and `why` it did not. Module state like `_WALLBOXES`: the browse is about
#: the network, and every device's document reads it.
_MDNS: dict[str, object] = {"adverts": None, "why": "not browsed", "heard": None}


async def _browse(echo) -> None:
    """Listen for Sungrow mDNS records, once, for every document of the run.

    What it hears decides whether Home Assistant can find a device without a
    search, which is why every document records it -- and records hearing
    nothing as that, never as "no dongle": a container, a VLAN or a firewall
    keeps multicast out as surely as an absent dongle does. Only the kind and
    model are printed: a console is pasted where anyone can read it.
    """
    echo("")
    echo(f"  listening for mDNS records for {network_names.BROWSE_SECONDS:.0f}s")
    try:
        browsed = await network_names.async_browse_result()
    except (RuntimeError, OSError) as error:
        _MDNS.update(adverts=None, why=f"{type(error).__name__}: {error}", heard=None)
        echo(f"  mDNS not browsed: {error}")
        return
    adverts = list(browsed.adverts)
    _MDNS.update(adverts=adverts, why=None, heard=browsed.heard)
    if not adverts:
        # Said apart, because they are different findings: nothing Sungrow
        # among a dozen other records is the device's silence, where nothing
        # at all is this machine's.
        echo(
            "  no Sungrow device answered over mDNS here"
            + (
                f" (nor did anything else: {browsed.heard} records heard)"
                if not browsed.heard
                else f" ({browsed.heard} other records heard)"
            )
        )
    for advert in adverts:
        board = advert.board
        behind = advert.inverter
        echo(
            f"  mDNS: a {advert.kind} ({board.model if board else 'unknown model'})"
            + (f", naming a {behind.model} behind it" if behind else "")
        )


async def _network_names(host: str, serials: list[str | None]) -> dict[str, object]:
    """Return the `network_names` section for the device at `host`.

    Asked after the device has been read, so the ARP cache has its MAC.
    """
    adverts = _MDNS.get("adverts")
    why = _MDNS.get("why")
    heard = _MDNS.get("heard")
    return network_names.network_section(
        host=host,
        device_serials=[serial for serial in serials if serial],
        adverts=adverts if isinstance(adverts, list) else None,
        browse_error=why if isinstance(why, str) else None,
        hostname=await async_hostname(host),
        mac_prefix=await network_names.async_mac_prefix(host),
        services_heard=heard if isinstance(heard, int) else None,
        on_segment=network_names.on_device_segment(host),
    )


async def _find(args, echo) -> list[Found]:
    """Find every device worth diagnosing, and ask each who it is.

    Identity first, for every address, because it is what tells one inverter
    on two paths from two inverters -- and the answer changes what every
    later question means.
    """
    unreadable = _UNREADABLE
    unreadable.clear()
    wallboxes = _WALLBOXES
    wallboxes.clear()
    managers = _MANAGERS
    managers.clear()
    string_inverters = _STRING_INVERTERS
    string_inverters.clear()
    echo("-" * 72)
    echo("1  Finding devices")
    echo("-" * 72)

    if args.host:
        addresses = []
        for host in args.host:
            # A wallbox at its own address has no 502, so asking it as an
            # inverter would only produce a document of nothing.
            found_wallbox = await wallbox_direct.async_identify(host)
            if isinstance(found_wallbox, wallbox_direct.Found):
                wallboxes.append(found_wallbox)
                echo(f"  {host}:{wallbox_direct.PORT}  a {found_wallbox.model} wallbox")
                if args.port == probe_link.TLS_PORT or not await probe_link._tcp_open(
                    host, args.port, 2.0
                ):
                    continue
            addresses.append((host, args.port))
    else:
        echo("")
        echo("  Which addresses to look at. The default below is this")
        echo("  machine's own network, worked out from its address -- on a")
        echo("  home network that is almost always the right answer, so press")
        echo("  Enter to accept it. Type a different one only if your inverter")
        echo("  is on another network, in the form 192.168.1.0/24.")
        echo("")
        echo("  Three ports get looked at, and they mean different devices:")
        for port, means, _readable in SWEEP_PORTS:
            echo(f"    {port}   {means}")
        echo("")
        echo("  A quiet address costs the full 4 seconds, so a network of 254")
        echo("  addresses takes about a minute per port. Nothing is written to")
        echo("  anything: this only opens a connection and closes it.")
        echo("")
        network = _ask_network(echo)
        addresses = []
        tls_hosts: list[str] = []
        for port, _means, readable in SWEEP_PORTS:
            echo(f"\n  sweeping {network} on port {port}")
            hosts, elapsed = await probe._sweep_addresses(network, port)
            echo(f"  {len(hosts)} answered in {elapsed:.1f}s")
            if readable:
                addresses += [(host, port) for host in hosts]
                continue
            # A wallbox or a Logger is read by its own map. What is left is a
            # WiNet-S, read below where its 502 found no inverter.
            for host in hosts:
                found_wallbox = await wallbox_direct.async_identify(host)
                if isinstance(found_wallbox, wallbox_direct.Found):
                    wallboxes.append(found_wallbox)
                    echo(f"    {host}:{port} a {found_wallbox.model} wallbox")
                    continue
                if found_tls := await ihomemanager_direct.async_identify_tls(host):
                    if not any(manager.host == host for manager in managers):
                        managers.append(found_tls)
                    echo(f"    {host}:{port} {found_tls.model}, over TLS")
                    continue
                if isinstance(found_wallbox, wallbox_direct.NoAnswer):
                    # Lost on the link, not refused: no claim about the port.
                    echo(
                        f"    {host}:{port} answered the sweep, then the link lost "
                        f"the question ({found_wallbox.error}); run again to know"
                    )
                    continue
                tls_hosts.append(host)
                echo(f"    {host}:{port} answered, Modbus inside TLS")
        plain = {host for host, _port in addresses}
        addresses += [
            (host, probe_link.TLS_PORT) for host in tls_hosts if host not in plain
        ]
        if not addresses:
            echo("")
            echo("  Nothing answered. An inverter reached over a VPN often needs")
            echo("  a longer timeout than a sweep uses, and one on another")
            echo("  subnet will not be found at all -- pass the address:")
            echo(f"    python {diagnosis_replay.SCRIPT_FILE} 192.168.1.50")
            typed = _ask_host(echo)
            if not typed:
                return []
            addresses = [(typed, args.port)]

    found = []
    unknown_247 = []
    echo("")
    for host, port in addresses:
        who = await probe.identify(host, port)
        # A current Logger1000 opens only 516, with TLS; a sweep finds it
        # there on its own, a typed address only by asking.
        if (
            who.error is not None
            and args.host
            and (found_tls := await ihomemanager_direct.async_identify_tls(host))
        ):
            if not any(manager.host == host for manager in managers):
                managers.append(found_tls)
            echo(f"  {host}:{found_tls.port}  {found_tls.model}, over TLS")
            continue
        if (
            who.error is not None
            and port != probe_link.TLS_PORT
            and await probe_link._tcp_open(host, probe_link.TLS_PORT, 2.0)
        ):
            # A WiNet-S may come with 502 off and the inverter on 516 alone.
            echo(f"  {host}:{port}  {probe.described(who)}")
            who_tls = await probe.identify(host, probe_link.TLS_PORT)
            if who_tls.error is None:
                port, who = probe_link.TLS_PORT, who_tls
        echo(f"  {host}:{port}  {probe.described(who)}")
        if port == probe_link.TLS_PORT and who.error is not None and not args.host:
            # A sweep's stray 516: nothing this tool knows answered there.
            unreadable.append((host, port))
            continue
        if who.kind == "ihomemanager":
            # Read by its own map, not the inverter's: every inverter block
            # refuses at unit 247. One device answering on 502 and 503 is
            # read once, on the first port it answered.
            if not any(manager.host == host for manager in managers):
                managers.append(
                    ihomemanager_direct.Found(
                        host,
                        port,
                        who.model or "iHomeManager",
                        tls=port == probe_link.TLS_PORT,
                    )
                )
            continue
        if who.kind == "logger":
            # A Logger with no inverter on units 1-5 of its endpoint. Read
            # like an iHomeManager, by its own package.
            if not any(manager.host == host for manager in managers):
                managers.append(
                    ihomemanager_direct.Found(
                        host, port, who.model, "logger", tls=port == probe_link.TLS_PORT
                    )
                )
            continue
        if who.kind == "micro_inverter":
            # Recognised by its model text, its map unpublished: read raw by
            # its own package, never by the hybrid's, and never written to.
            if not any(manager.host == host for manager in managers):
                managers.append(
                    ihomemanager_direct.Found(
                        host,
                        port,
                        who.model or "microinverter",
                        "micro_inverter",
                        tls=port == probe_link.TLS_PORT,
                    )
                )
            continue
        if who.kind == "string_inverter":
            # An SG: the hybrid map past 5035 means nothing on it, and its
            # holding registers mean other things, so it never reaches
            # `_diagnosis` and nothing ever writes to it.
            if not any(sg.host == host for sg in string_inverters):
                string_inverters.append(
                    string_inverter_direct.Found(
                        host, port, args.unit or who.unit or 1, who.model or "SG"
                    )
                )
            continue
        if who.kind == "unit247":
            # Something at unit 247 that is neither: its type code is the
            # finding, and nothing here knows how to read it.
            unknown_247.append(who.device_type_code)
            continue
        # The unit that answered, not the flag's default. Where `--unit` was
        # given explicitly it still wins, because somebody passing it knows
        # something the probe does not.
        found.append(Found(host, port, args.unit or who.unit or 1, who))

    for code in sorted(set(unknown_247)):
        echo("")
        echo(f"  A device answered at unit 247 with type code 0x{code:04X}, which is")
        echo("  neither an iHomeManager's (0x072A) nor a known Logger's. This")
        echo("  diagnosis cannot read it; its type code is worth reporting on the")
        echo("  tracker as it is.")
    if managers:
        echo("")
        echo(
            "  An iHomeManager, Logger or microinverter answered. It is read after the"
        )
        echo("  inverters, into a document of its own.")
        if not found and any(manager.kind == "logger" for manager in managers):
            echo("")
            echo("  No inverter answered on units 1-5. A Logger gives the inverters")
            echo("  behind it unit ids of its own, listed on its web page, and this")
            echo(
                "  diagnosis only looks at 1-5. Say on the tracker which unit ids your"
            )
            echo("  Logger lists, beside this document.")
        elif not found:
            echo("")
            echo("  No inverter was found at these addresses. An iHomeManager")
            echo("  does not forward its inverters: Sungrow's own note says it")
            echo("  carries only system energy dispatch data, not the devices")
            echo("  behind it. So the inverter is a separate address -- sweep")
            echo("  for it, or pass it as well:")
            echo(f"    python {diagnosis_replay.SCRIPT_FILE} 192.168.1.50")

    _report_shared_serials(found, echo)
    # Addresses given on the command line are all diagnosed: they are the
    # choice, and asking again would stop a replay from running unattended.
    if len(found) > 1 and not args.host:
        echo("")
        keys = [f"{entry.host}:{entry.port}" for entry in found] + ["all"]
        labels = {key: key for key in keys}
        labels["all"] = f"all {len(found)} of them, one after another"
        chosen = probe_asking._ask_menu(keys, labels, "all")
        if chosen != "all":
            found = [entry for entry in found if f"{entry.host}:{entry.port}" == chosen]
    return found


def _report_shared_serials(found: list[Found], echo) -> None:
    """Say out loud when one inverter answers at two addresses.

    An inverter with a cable in its own LAN port *and* a WiNet-S dongle
    answers at both addresses with the same serial, and every reading differs
    between them -- which measuring
    points are forwarded, which unit ids exist, whether 0xFFFF arrives as 0.
    Two documents from one machine are useful, and only if the file says so.
    """
    serials: dict[str, list[Found]] = {}
    for entry in found:
        if entry.who.serial:
            serials.setdefault(entry.who.serial, []).append(entry)
    for serial, entries in serials.items():
        if len(entries) < 2:
            continue
        where = ", ".join(f"{entry.host}:{entry.port}" for entry in entries)
        echo("")
        echo(f"  Note: {where} report the same serial.")
        echo("  That is one inverter reached two ways -- typically a cable in")
        echo("  the inverter and a dongle beside it. Both are worth scanning,")
        echo("  and each answer below applies to the path being scanned, not")
        echo("  to the machine.")
        del serial


def _ask_network(echo) -> str:
    """Ask which network to sweep, until the answer is one that can be swept.

    Checked here rather than left to the sweep, because the sweep refuses
    once per port and is then followed by "Nothing answered", which reads as
    a fact about the network rather than about the typing -- `192.168.3`
    typed for `192.168.178.3/24`, say.
    """
    default = probe._default_network()
    while True:
        network = probe_asking._ask(
            "Network to scan -- Enter to accept, or type another range", default
        )
        try:
            hosts_in(network)
        except NetworkTooLarge as error:
            echo(f"  {error}")
        except ValueError:
            echo(f"  {network!r} is not a network. Type it as an address and a")
            echo("  prefix, e.g. 192.168.178.0/24 -- or one address on its own.")
        else:
            return network


def _ask_host(echo) -> str:
    """Ask for one address, refusing an IP address with a part missing.

    A hostname is allowed, so not everything must parse as an address -- but
    something made only of digits and dots is meant as one, and must be
    whole. The resolver would otherwise accept `192.168.3` as 192.168.0.3, an
    inet_aton shorthand nobody types on purpose, and connect somewhere else.
    """
    while True:
        typed = probe_asking._ask("Or type an address now (blank to give up)")
        if not typed or not all(c.isdigit() or c == "." for c in typed):
            return typed
        try:
            ipaddress.ip_address(typed)
        except ValueError:
            echo(f"  {typed!r} is not a whole address -- it needs four parts,")
            echo("  e.g. 192.168.178.3.")
        else:
            return typed
