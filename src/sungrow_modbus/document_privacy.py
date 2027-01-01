"""What leaves the building: stand-ins for serials, and how much of an address."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
import hashlib
import ipaddress
import re
from typing import Any

#: Words that may never appear in a published key or label. Values *or* names.
#:
#: One entry, and it earns its own constant: a serial travels under names --
#: a field called `sungrow_inverter_serial`, a probe labelled "wallbox
#: serial" -- and as raw words a string check cannot see, so the name is what
#: is filtered.
NEVER_PUBLISH = ("serial",)


#: What a stand-in serial always begins with, and cannot occur in a real one.
STAND_IN_PREFIX = "anon-"

#: How many digits a stand-in has. Few on purpose: a serial is one letter and
#: about ten characters, some 3.6e10 possibilities, so a stand-in as long as
#: the serial names one or two of them to anyone who hashes them all. Six
#: digits leave about 50,000 serials behind each stand-in and still keep the
#: devices of this project apart (`.wiki/wiki/concepts/serial-anonymization.md`).
STAND_IN_DIGITS = 6


def stand_in(serial: str) -> str:
    """Return a stable stand-in for a serial, that cannot be read as one.

    Derived from a hash rather than at random, so one machine always maps to
    one stand-in: published files stay diffable across reads and two setups
    stay distinguishable, without the real serials leaving the building.

    The `anon-` prefix is the point. A stand-in that kept a serial's shape
    would look exactly like a serial: somebody quoting it into an issue,
    searching for it, or comparing it against the label on a wall gets a
    plausible wrong answer, and the field being called
    `serial_anonymized_hashed` does not help once the value has been copied
    out of it.

    Both producers call this, so one device gets one stand-in whichever tool
    read it -- which is exactly what the hash exists to provide.
    """
    if not serial:
        return serial
    return hashed_stand_in(serial.encode("ascii", "replace"))


def hashed_stand_in(data: bytes) -> str:
    """Return the stand-in for any bytes: `STAND_IN_DIGITS` digits of a hash.

    Short on purpose: many values share one stand-in, where a full hash of a
    short identifier could be searched back to it.
    """
    digest = hashlib.sha256(data).hexdigest()
    digits = "".join(str(int(character, 16) % 10) for character in digest)
    return f"{STAND_IN_PREFIX}{digits[:STAND_IN_DIGITS]}"


#: A stand-in of any length, as older versions made them as long as the serial.
_ANY_STAND_IN = re.compile(
    rf"{re.escape(STAND_IN_PREFIX)}(\d{{{STAND_IN_DIGITS + 1},}})"
)


def shortened(text: str) -> str:
    """Return `text` with every longer stand-in cut to `STAND_IN_DIGITS`.

    A stand-in was once as long as its serial; its first digits are today's,
    so a document from an older version names the same device after this.
    """
    return _ANY_STAND_IN.sub(
        lambda found: f"{STAND_IN_PREFIX}{found.group(1)[:STAND_IN_DIGITS]}", text
    )


def publishable(name: str) -> bool:
    """Whether a key or label may appear in a published document at all."""
    return not any(word in name.lower() for word in NEVER_PUBLISH)


def last_two_octets(host: str) -> str | None:
    """Return the last two octets of an IPv4 address, each zero-filled.

    Strings rather than numbers, because JSON cannot write a leading zero.
    Three digits is the widest an octet gets, so every value is the same
    width: "178.029" beside "178.114" lines up in a table and sorts as text
    in the order an address sorts, where 4, 28 and 128 as numbers-in-text
    would not.

    Two octets rather than one because the third is what separates one
    contributor's network from another's -- several installations on record
    share a router's default network, which one octet cannot tell apart.

    A hostname has no octets, and neither does an IPv6 address; both are
    perfectly ordinary things to point this script at, so both give None
    rather than a guess at the last things after a dot.
    """
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        return None
    if address.version != 4:
        return None
    third, fourth = str(address).split(".")[2:]
    return f"{int(third):03d}.{int(fourth):03d}"


#: The networks whose addresses name no house, so a document may carry one in
#: full: RFC 1918's three, which every home network is numbered from, the
#: loopback (a proxy or a simulator on the reading machine) and link-local (a
#: cable straight into the LAN port, the same numbers on every such device).
#: Anything else -- a public address, and 100.64.0.0/10, which names one node
#: of a carrier's or a VPN's network -- is never published, in part or whole.
#: `scripts/dev/check_privacy.py` lets no other address into the tree.
LAN_NETWORKS: tuple[ipaddress.IPv4Network, ...] = tuple(
    ipaddress.IPv4Network(network)
    for network in (
        "10.0.0.0/8",
        "172.16.0.0/12",
        "192.168.0.0/16",
        "127.0.0.0/8",
        "169.254.0.0/16",
    )
)

#: What a document says where it may not say the address.
ADDRESS_HIDDEN = "xxx.xxx"


def lan_address(host: str) -> str | None:
    """Return the address when it is one of `LAN_NETWORKS`, else None.

    Published without asking: it tells a reading at the inverter's LAN port
    from one at a WiNet-S of the same house, and says nothing of where the
    house is. A hostname, a DynDNS name, an IPv6 address and a public IPv4
    address all give None, and nothing of them reaches a document.
    """
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        return None
    if address.version != 4:
        return None
    if not any(address in network for network in LAN_NETWORKS):
        return None
    return str(address)


def address_tail(host: str) -> str:
    """Return the last two octets of a LAN address, or `xxx.xxx`.

    The field every document has carried, and what a file name tells two
    devices of one house apart by. Of an address that is not `lan_address`'s
    not even the tail is given: half a public address is half a location.
    """
    address = lan_address(host)
    return (last_two_octets(address) if address else None) or ADDRESS_HIDDEN


def address_fields(host: str) -> dict[str, str]:
    """Return what a document says about the address it was read at.

    `ip_address_last_two_octets` always, `lan_address` only where there is
    one: a document without it was read at something that is not published,
    or written before the key existed.
    """
    fields = {"ip_address_last_two_octets": address_tail(host)}
    address = lan_address(host)
    if address:
        fields["lan_address"] = address
    return fields


def carries_serial(value: object, serials: Iterable[str | None]) -> bool:
    """Whether a reading's text contains one of `serials`.

    A serial can sit in a field that is not named for it, which `publishable`
    cannot know: a device name the owner typed, a text register nobody
    documented.
    """
    return isinstance(value, str) and any(
        serial in value for serial in serials if serial
    )


def _text_words(text: str) -> list[tuple[int, ...]]:
    """Return the word runs a text is held as, high byte first and low first."""
    data = text.encode("ascii", errors="ignore")
    if len(data) % 2:
        data += b"\0"
    high = tuple((data[i] << 8) | data[i + 1] for i in range(0, len(data), 2))
    low = tuple((data[i + 1] << 8) | data[i] for i in range(0, len(data), 2))
    return [high, low]


def mask_serial_words(
    dump: Mapping[str, object], serials: Iterable[str | None]
) -> dict[str, object]:
    """Return a dump with every run of words spelling a serial blanked.

    Each package masks the address its serial is documented at. This catches
    the one that is not documented -- a serial a device repeats elsewhere --
    in either byte order, since a dongle and a cable do not agree on it. A
    blanked word is None, as a masked one is.
    """
    out: dict[str, object] = {
        space: dict(values) if isinstance(values, dict) else values
        for space, values in dump.items()
    }
    runs = [
        run
        for serial in serials
        if serial and len(serial) >= 4
        for run in _text_words(serial)
    ]
    for values in out.values():
        if not isinstance(values, dict):
            continue
        for address in list(values):
            try:
                start = int(address)
            except ValueError:
                continue
            for run in runs:
                if all(
                    values.get(str(start + i)) == word for i, word in enumerate(run)
                ):
                    for i in range(len(run)):
                        values[str(start + i)] = None
    return out


#: Where a failed connection names its target: the Modbus library's text, the
#: one pymodbus adds to its own errors, and the operating system's refusal.
_TARGETS: tuple[tuple[re.Pattern[str], str], ...] = (
    (
        re.compile(r"(could not (?:connect to|open serial port)) [^\s'\",;)]+"),
        r"\1 the device",
    ),
    (re.compile(r"\[(Async\w+) [^\]]*\]"), r"[\1]"),
    (re.compile(r"(Connect call failed) \([^)]*\)"), r"\1"),
)


def without_targets(value: Any) -> Any:
    """Return `value` with the address taken out of every error text in it.

    A run records why a step failed in the error's own words, and those name
    the host the link could not be reopened to. Applied where a document or a
    run's block is built, and again where Home Assistant hands a file out,
    because runs kept from before this carry the text.
    """
    if isinstance(value, str):
        for pattern, replacement in _TARGETS:
            value = pattern.sub(replacement, value)
        return value
    if isinstance(value, dict):
        return {key: without_targets(item) for key, item in value.items()}
    if isinstance(value, list | tuple):
        return [without_targets(item) for item in value]
    return value


def filename_part(text: str) -> str:
    """Return text as one part of a document's filename: a-z, 0-9 and dashes.

    A contributor's name arrives as free text and lands in a filename in a
    public repository, so every other character becomes a dash.
    """
    return "".join(c if c.isalnum() else "-" for c in text.lower()).strip("-")
