"""No address that could be somebody's may reach the tracked tree.

The sibling of `test_no_real_serials.py`, for the other half of the rule in
`AGENTS.md`. A LAN address (RFC 1918's 10.0.0.0/8, 172.16.0.0/12 and
192.168.0.0/16) may be published, anyone's: every home network uses them, a
contributor gives one so a device can be told apart later, and it says nothing
of where the house is. Anything that does is kept out: a public address, and a
carrier-grade one (100.64.0.0/10, Tailscale's too), which names one node.

So this reads every dotted quad in every file git tracks and requires each to
be in a range that is nobody's (LAN, loopback, link-local, documentation,
multicast), a network (its last octet 0), or on the list in
`scripts/dev/check_privacy.py` with a reason: a document's four-part version,
a public DNS server. A new one therefore fails until somebody adds it there
deliberately, which is the moment to ask whether it was copied from a reading.

An IPv6 address, a MAC address and a DynDNS name are matched too. Any other
hostname is not: a reviewer, not this test, keeps those out.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent

_spec = importlib.util.spec_from_file_location(
    "check_privacy", REPO / "scripts" / "dev" / "check_privacy.py"
)
assert _spec is not None and _spec.loader is not None
check_privacy = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check_privacy)


def _tracked_text() -> list[tuple[str, str]]:
    """Return every tracked file's text but this one's, which is examples."""
    texts = []
    for name, data in check_privacy.tracked():
        if name in check_privacy.EXAMPLES:
            continue
        try:
            texts.append((name, data.decode("utf-8")))
        except UnicodeDecodeError:
            continue
    return texts


def test_this_file_is_the_one_holding_examples() -> None:
    assert Path(__file__).relative_to(REPO).as_posix() in check_privacy.EXAMPLES


def test_every_address_is_nobodys_or_declared() -> None:
    unknown: dict[str, list[str]] = {}
    for name, text in _tracked_text():
        for address in check_privacy.unknown_addresses(text):
            unknown.setdefault(address, []).append(name)
    assert not unknown, (
        "addresses that are not LAN addresses and not declared -- if one was "
        f"copied from a reading, replace it with one from 192.0.2.0/24: {unknown}"
    )


def test_nothing_on_the_list_is_unused() -> None:
    """A stale entry is leave nobody is using, and would let a real one back."""
    used: set[str] = set()
    for _name, text in _tracked_text():
        used |= check_privacy.public_addresses(text)
    assert not check_privacy.ALLOWED_ADDRESSES.keys() - used


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("host 100.64.7.7:502", {"100.64.7.7"}),
        ("100.64.7.0/24", set()),
        ("host 84.200.7.7:502", {"84.200.7.7"}),
        ("172.20.7.7", set()),
        ("172.32.7.7", {"172.32.7.7"}),
        ("host 192.168.7.7:502", set()),
        ("10.9.8.7", set()),
        ("192.0.2.7", set()),
        ("127.0.0.1", set()),
        ("255.255.255.0 and 255.255.255.255", set()),
        ("169.254.1.2", set()),
        ("224.0.0.251:5353", set()),
        ("1.2.84.200.7.7", set()),
        ("999.1.1.1", set()),
    ],
)
def test_what_counts_as_an_address(text: str, expected: set[str]) -> None:
    assert check_privacy.public_addresses(text) == expected


def test_a_declared_address_is_let_through() -> None:
    declared = next(iter(check_privacy.ALLOWED_ADDRESSES))
    assert check_privacy.public_addresses(declared) == {declared}
    assert check_privacy.unknown_addresses(declared) == set()


@pytest.mark.parametrize(
    ("text", "is_found"),
    [
        ("host 2a02:8109:1:2::7", True),
        ("[2a02:8109:1:2:3:4:5:6]:502", True),
        ("fd12:3456:789a::1", True),
        ("fe80::1", False),
        ("fe80::a6cf:12ff:fe01:203", True),
        ("2001:db8::1", False),
        ("::1 and ff02::fb", False),
        ("at 12:34:56, a::method", False),
        ("a4:cf:12:99:02:03", True),
        ("A4-CF-12-99-02-03", True),
        ("A4-CF-12-01-02-03", False),
        ("my-house.duckdns.org", True),
        ("abc123.myfritz.net", True),
        ("my-house.dyndns.org:502", True),
        ("abcdef.ui.nabu.casa", True),
        ("duckdns.org", False),
        ("homeassistant.local", False),
        ("app.my.home-assistant.io", False),
    ],
)
def test_what_else_names_a_house(text: str, is_found: bool) -> None:
    assert bool(check_privacy.unknown_addresses(text)) is is_found


def test_no_invented_mac_is_unused() -> None:
    text = "\n".join(text for _name, text in _tracked_text())
    used = {
        match.group().lower().replace("-", ":")
        for match in check_privacy.MAC.finditer(text)
    }
    assert not check_privacy.FABRICATED_MACS.keys() - used
