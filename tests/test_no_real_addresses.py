"""No other owner's LAN address may reach the tracked tree.

The sibling of `test_no_real_serials.py`, for the other half of the rule in
`AGENTS.md`: most devices this repository has read belong to other people,
who lent them for a test and did not agree to their network being published.
The diagnosis documents carry two octets at most, and only with leave; this
holds the rest of the tree to the same.

It matches every private-range IPv4 address (RFC 1918, link-local and the
carrier-grade range: where a house's devices live) in every file git tracks,
and requires each to be a network (its last octet 0) or on the list below
with a reason. A new address in a test therefore fails until somebody adds
it here deliberately, which is the moment to ask whether it was copied from
a reading. Public and documentation addresses (`192.0.2.0/24`, the stand-in
of choice) are not a house's, and dotted version numbers are not addresses,
so neither is matched.
"""

from __future__ import annotations

import ipaddress
from pathlib import Path
import re
import subprocess

import pytest

REPO = Path(__file__).resolve().parent.parent

#: A dotted quad, not part of a longer dotted run (a version, an OID).
DOTTED_QUAD = re.compile(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.]*\d)")

#: Where a house's devices live.
PRIVATE = tuple(
    ipaddress.ip_network(network)
    for network in (
        "10.0.0.0/8",
        "172.16.0.0/12",
        "192.168.0.0/16",
        "169.254.0.0/16",
        "100.64.0.0/10",
    )
)

#: Private addresses known not to be another owner's, and why each is here.
#:
#: Adding to this list is a deliberate act. An address copied from a reading
#: does not belong here: replace it with one from `192.0.2.0/24`.
ALLOWED = {
    # The maintainer's own house, which they chose to publish (2026-11-15).
    "192.168.178.35": "the maintainer's SH10RT",
    "192.168.178.36": "the maintainer's second Modbus listener, no unit replies",
    "192.168.178.125": "the maintainer's Home Assistant and proxy",
    # The same tail in other networks, for the tests of the tail.
    "172.17.178.35": "the maintainer's tail in a Docker network",
    "10.1.178.35": "the maintainer's tail in a 10/8 network",
    # Containers.
    "172.17.0.1": "Docker's default bridge gateway",
    "172.17.0.2": "the first container on Docker's default bridge",
    "172.17.0.9": "a container on Docker's default bridge",
    "192.168.65.7": "Docker Desktop's host address, as it names it",
    # Examples in prose and prompts.
    "192.168.178.3": "the diagnosis's example of a typed address",
    "192.168.0.3": "what `192.168.3` resolves to, the typo the diagnosis catches",
    "192.168.178.9": "an invented third host for the address sort",
    "192.168.178.20": "an invented local route, for its prefix only",
    # Invented: a home router's default network, one fixture each.
    "192.168.1.1": "invented: the router",
    "192.168.1.10": "invented",
    "192.168.1.36": "invented",
    "192.168.1.50": "invented: the usual inverter stand-in",
    "192.168.1.51": "invented: a second device beside it",
    "192.168.1.52": "invented: a third device beside it",
    "192.168.1.60": "invented",
    "192.168.1.61": "invented",
    "192.168.1.62": "invented",
    "192.168.1.70": "invented",
    "192.168.1.80": "invented",
    "192.168.1.99": "invented: an address nothing answers",
    "192.168.1.254": "invented: the top of the network",
    "192.168.50.10": "invented",
    # Invented: a two-inverter house, each with its own port and a WiNet-S.
    "192.168.60.20": "invented: inverter A through its WiNet-S",
    "192.168.60.21": "invented: inverter B's own LAN port",
    "192.168.60.24": "invented: inverter B through its WiNet-S",
    "192.168.60.26": "invented: inverter A's own LAN port",
    "192.168.60.40": "invented",
    "192.168.60.99": "invented: an address nothing answers",
    "192.168.60.125": "invented: a Modbus proxy",
    # Invented in 10/8.
    "10.0.0.4": "invented",
    "10.0.0.5": "invented",
    "10.0.0.7": "invented",
    "10.0.0.17": "invented",
    "10.0.0.128": "invented: a three-digit last octet",
    "10.1.2.3": "invented",
    "10.20.30.40": "invented",
}


def _tracked_text() -> list[tuple[str, str]]:
    """Return every tracked file's text but this one's, whose list is the leave."""
    names = subprocess.run(
        ["git", "ls-files", "-z"], cwd=REPO, capture_output=True, check=True
    ).stdout.split(b"\0")
    texts = []
    for name in filter(None, names):
        path = REPO / name.decode()
        if path == Path(__file__).resolve():
            continue
        try:
            texts.append((name.decode(), path.read_text(encoding="utf-8")))
        except (UnicodeDecodeError, FileNotFoundError, IsADirectoryError):
            continue
    return texts


def _private(text: str) -> set[str]:
    """Return the private-range host addresses in `text`."""
    found = set()
    for match in DOTTED_QUAD.findall(text):
        try:
            address = ipaddress.IPv4Address(match)
        except ValueError:
            continue
        if (
            any(address in network for network in PRIVATE)
            and match.split(".")[3] != "0"
        ):
            found.add(match)
    return found


def test_every_private_address_is_a_known_stand_in() -> None:
    unknown: dict[str, list[str]] = {}
    for name, text in _tracked_text():
        for address in _private(text) - ALLOWED.keys():
            unknown.setdefault(address, []).append(name)
    assert not unknown, (
        "private addresses not known to be stand-ins -- if one was copied from a "
        f"reading, replace it with one from 192.0.2.0/24: {unknown}"
    )


def test_nothing_on_the_list_is_unused() -> None:
    """A stale entry is leave nobody is using, and would let a real one back."""
    used: set[str] = set()
    for _name, text in _tracked_text():
        used |= _private(text)
    assert not ALLOWED.keys() - used


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("host 192.168.7.7:502", {"192.168.7.7"}),
        ("10.9.8.7/24", {"10.9.8.7"}),
        ("192.168.7.0/24", set()),
        ("192.0.2.7", set()),
        ("version 1.0.2.9 of the document", set()),
        ("1.2.192.168.7.7", set()),
        ("169.254.1.2", {"169.254.1.2"}),
    ],
)
def test_what_counts_as_an_address(text: str, expected: set[str]) -> None:
    assert _private(text) == expected
