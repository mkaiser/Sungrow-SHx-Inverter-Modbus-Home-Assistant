"""The iHomeManager's capability test: its documented limitations, as a table.

Sungrow's *Communication Protocol of iHomeManager* V1.0.2, table 4; the notes
are `.wiki/raw/protocol-controls-sg-ihomemanager-logger-2026-11-28.md`. Two
readbacks, and nothing that moves power:

* **`feed_in_limitation_readback`**: holding 8031, the feed-in ratio, set to
  100 %, then 8028, the feed-in limitation, switched on; each read back; the
  switch put back first, then the ratio. At 100 % the limitation caps export
  at the system's whole rated power, so it limits nothing while on.
* **`active_power_limitation_readback`**: the same with 8052 and 8051, the
  limitation at the inverters' AC port.

**Each writes only from a state the document describes, and only while the
limitation is off.** The switch must read one of its documented words for
off and the ratio a value in 0-1000; otherwise the check is skipped before
anything is written. The one unit read here holds 8051 = 0 and 8052 = 0x7FFF,
neither documented, and its original could not be written back. And a
limitation that is on is a site's grid setting: lifting it to 100 %, even for
a readback, is not this test's to do.

The words are the device's own: 8028 reads 0x55 for off where V1.0.2 says 0
(evcc, and the unit read here), so both pairs are known and a write uses the
pair the device read. Never written: the EMS mode and the forced charge
(8024-8026), the VPP heartbeat (8033), start/stop (8047, the whole system),
the charger (8048-8050).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from ..addresses import reg
from ..capability_test.documented import (
    Check,
    Control,
    Port,
    Sample,
    Table,
    Write,
    switch,
)

#: Restored before its ratio (lower rank first), so the limitation is never on
#: with the house's own ratio while the test's is going back.
FEED_IN_SWITCH = Control(
    "feed_in_limitation",
    reg(8028),
    encodings=((0xAA, 0x55), (1, 0)),
    restore_rank=-1,
)
FEED_IN_RATIO = Control("feed_in_limitation_ratio", reg(8031), low=0, high=1000)
ACTIVE_SWITCH = Control(
    "active_power_limitation",
    reg(8051),
    encodings=((0xAA, 0x55),),
    restore_rank=-1,
)
ACTIVE_RATIO = Control("active_power_limit_ratio", reg(8052), low=0, high=1000)

#: 100 %, in the ratio's 0.1 %: a limitation that limits nothing.
FULL = 1000
#: What is written where the ratio already holds 100 %, so the readback shows a
#: change: 99 %, which still limits nothing a house exports.
NEARLY_FULL = 990


def _full_while_off(
    switch_: Control, ratio: Control
) -> Callable[[Mapping[str, int], Sample], int | None]:
    """Return the ratio to write, or None where the check must not write at all.

    None unless the switch reads off in a documented encoding and the ratio a
    documented value: the first write of the check, so a None writes nothing.
    """

    def choose(snapshot: Mapping[str, int], _sample: Sample) -> int | None:
        word = snapshot[switch_.name]
        pair = switch_.encoding_of(word)
        if pair is None or word != pair[1]:
            return None
        held = snapshot[ratio.name]
        if not ratio.low <= held <= ratio.ceiling:
            return None
        return NEARLY_FULL if held == FULL else FULL

    return choose


async def sample(port: Port) -> dict[str, Any]:
    """Read what the system is doing: the inverters' and the grid's power.

    The readbacks judge nothing by it; it says what the house was doing while
    a limitation at 100 % was on. Raises on a lost link, as a sample must.
    """
    words = await port.read("input", reg(8155), 4)

    def signed(low: int, high: int) -> int:
        value = (high << 16) | low
        return value - (1 << 32) if value & 0x80000000 else value

    return {
        "inverter_w": signed(words[0], words[1]) * 10,
        "grid_w": signed(words[2], words[3]) * 10,
    }


TABLE = Table(
    device="iHomeManager",
    sample=sample,
    checks=(
        Check(
            name="feed_in_limitation_readback",
            writes=(
                Write(FEED_IN_RATIO, _full_while_off(FEED_IN_SWITCH, FEED_IN_RATIO)),
                switch(FEED_IN_SWITCH, True),
            ),
        ),
        Check(
            name="active_power_limitation_readback",
            writes=(
                Write(ACTIVE_RATIO, _full_while_off(ACTIVE_SWITCH, ACTIVE_RATIO)),
                switch(ACTIVE_SWITCH, True),
            ),
        ),
    ),
)

#: Every check, by the leave each needs: pressing *Diagnosis: start* in an
#: extended mode. None of them moves power, so none has an option of its own.
LIMITATION_CHECKS = frozenset(
    {"feed_in_limitation_readback", "active_power_limitation_readback"}
)

#: What auto repeat waits for: nothing. The iHomeManager is powered from the
#: grid and answers day and night, and a readback needs no sun.
NEEDS: dict[str, tuple[str, Callable[[Sample], bool]]] = {
    name: ("a run", lambda _sample: True) for name in LIMITATION_CHECKS
}


def firmware_key(device: Any) -> str:
    """Return what the evidence is kept for: the application software version."""
    return str(getattr(device, "software_version", None) or "unknown")
