"""Telling the development simulator from a device.

A simulator stores the word it is handed and computes no power flows, so a
capability test run against one is evidence about nothing
(`capability_test.Options.simulated`). The terminal script is told
(`--simulated`); an integration is not, and asks here.

Told by its serial alone: every seed answers a placeholder
(`PLACEHOLDER_SERIALS`), on whatever host, and `scripts/dev/simulator.py`
answers no other. Not by a loopback host: a real inverter may be reached on
127.0.0.1 through a Modbus proxy on the Home Assistant machine (#845). What
this does not see is some
other simulator answering a real-looking serial; it computes no power flows,
so the behavioural checks find nothing there to judge.
"""

from __future__ import annotations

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


def why(serial: str | None) -> str | None:
    """Return why a device counts as a simulator, or None where it does not."""
    if serial is not None and serial.strip() in PLACEHOLDER_SERIALS:
        return "its serial is the simulator's placeholder"
    return None
