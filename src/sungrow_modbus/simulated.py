"""Telling the development simulator from a device.

A simulator stores the word it is handed and computes no power flows, so a
capability test run against one is evidence about nothing
(`capability_test.Options.simulated`). The terminal script is told
(`--simulated`); an integration is not, and asks here.

Two signs, each enough, and both err towards "simulated": a real inverter
reached through a tunnel on the loopback address gets a stamped run and
unlocks nothing. What neither sees is a simulator started with a serial of
its own on another host.
"""

from __future__ import annotations

import ipaddress

#: The serials the simulator's seeds answer: the placeholder
#: (`scripts/generate/generate_simulator_registers.py`), and the second one a
#: second simulator is started with for a cluster (`scripts/dev/screenshot.py`).
#: No device has either: a real serial is a letter and ten characters.
PLACEHOLDER_SERIAL = "A123456789"
SECOND_PLACEHOLDER_SERIAL = "A987654321"
PLACEHOLDER_SERIALS = frozenset({PLACEHOLDER_SERIAL, SECOND_PLACEHOLDER_SERIAL})

#: What a stamped run says of itself, in its `conditions`.
MEANS = (
    "made against a simulator, which stores the word it is handed: nothing "
    "in this run is evidence about a device"
)


def _loopback(host: str) -> bool:
    """Whether `host` names this machine itself."""
    name = host.strip().strip("[]").lower()
    if name == "localhost" or name.endswith(".localhost"):
        return True
    try:
        return ipaddress.ip_address(name).is_loopback
    except ValueError:
        return False


def why(serial: str | None, host: str | None) -> str | None:
    """Return why a device counts as a simulator, or None where it does not."""
    if serial is not None and serial.strip() in PLACEHOLDER_SERIALS:
        return "its serial is the simulator's placeholder"
    if host and _loopback(host):
        return "it is reached on this machine's own loopback address"
    return None
