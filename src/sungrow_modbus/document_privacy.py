"""What leaves the building: stand-ins for serials, and how much of an address."""

from __future__ import annotations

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
    digest = hashlib.sha256(serial.encode("ascii", "replace")).hexdigest()
    digits = "".join(str(int(character, 16) % 10) for character in digest)
    # As many digits as the real serial had, so two setups stay as
    # distinguishable as they were, behind a prefix no Sungrow serial carries.
    return f"{STAND_IN_PREFIX}{digits[: len(serial)]}"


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
    share a router's default network, which one octet cannot tell apart. It
    is also the more revealing half, which is why it is asked for rather
    than taken.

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


def address_tail(host: str, permitted: bool) -> str:
    """Return the published address tail, or a refusal to say.

    Only ever with permission: the tail is asked for rather than taken, and
    without it this reads `xxx.xxx` -- a document with that in it is complete
    rather than damaged. A hostname or an IPv6 address has no octets and
    reads the same.
    """
    if not permitted:
        return "xxx.xxx"
    return last_two_octets(host) or "xxx.xxx"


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
