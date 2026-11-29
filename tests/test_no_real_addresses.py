"""No other owner's LAN address may reach the tracked tree.

The sibling of `test_no_real_serials.py`, for the other half of the rule in
`AGENTS.md`: most devices this repository has read belong to other people,
who lent them for a test and did not agree to their network being published.
The diagnosis documents carry two octets at most, and only with leave; this
holds the rest of the tree to the same.

It matches every link-local (169.254.0.0/16) and carrier-grade
(100.64.0.0/10) IPv4 address in every file git tracks, and requires each to
be a network (its last octet 0) or on the list below with a reason. A new
address there therefore fails until somebody adds it here deliberately, which
is the moment to ask whether it was copied from a reading. Public and
documentation addresses (`192.0.2.0/24`, the stand-in of choice) are not a
house's, and dotted version numbers are not addresses, so neither is matched.
Nor are RFC 1918's 10.0.0.0/8, 172.16.0.0/12 and 192.168.0.0/16: the
maintainer allowed every address in them (2026-11-29), so a reviewer, not
this test, keeps another owner's address out of those three.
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

#: Where a house's devices live, but for RFC 1918's, allowed outright.
PRIVATE = tuple(
    ipaddress.ip_network(network)
    for network in (
        "169.254.0.0/16",
        "100.64.0.0/10",
    )
)

#: Private addresses known not to be another owner's, and why each is here.
#:
#: Adding to this list is a deliberate act. An address copied from a reading
#: does not belong here: replace it with one from `192.0.2.0/24`.
ALLOWED: dict[str, str] = {}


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
        ("host 100.64.7.7:502", {"100.64.7.7"}),
        ("100.64.7.0/24", set()),
        ("172.20.7.7", set()),
        ("host 192.168.7.7:502", set()),
        ("10.9.8.7", set()),
        ("192.0.2.7", set()),
        ("version 1.0.2.9 of the document", set()),
        ("1.2.192.168.7.7", set()),
        ("169.254.1.2", {"169.254.1.2"}),
    ],
)
def test_what_counts_as_an_address(text: str, expected: set[str]) -> None:
    assert _private(text) == expected
