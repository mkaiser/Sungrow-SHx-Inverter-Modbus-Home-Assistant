"""The iHomeManager's capability test: its documented limitations, as a table.

Sungrow's *Communication Protocol of iHomeManager* V1.0.2, table 4; the notes
are `.wiki/raw/protocol-controls-sg-ihomemanager-logger-2026-11-28.md`. Two
readbacks, and one check that caps export for half a minute:

* **`feed_in_limitation_readback`**: holding 8031, the feed-in ratio, set to
  100 %, then 8028, the feed-in limitation, switched on; each read back; the
  switch put back first, then the ratio. At 100 % the limitation caps export
  at the system's whole rated power, so it limits nothing while on.
* **`active_power_limitation_readback`**: the same with 8052 and 8051, the
  limitation at the inverters' AC port.
* **`feed_in_limitation_effect`**: while the house exports over
  `EXPORT_FLOOR_W`, the feed-in ratio set to about half of what it exports,
  as a share of the system's rated power (8145), then switched on; the grid
  power (8157) has to settle at or under it, and recovers once both are put
  back. **8157's sign is not documented**, so the check judges its size, and
  runs only where the inverters make more than the house uses (8155 against
  8159) and the grid carries over the floor: export, whichever sign it has.
  Each run records the sign it saw, which settles it.

**Each writes only from a state the document describes, and only while the
limitation is off.** The switch must read one of its documented words for
off and the ratio a value in 0-1000; otherwise the check is skipped before
anything is written. Both units read here hold 8051 = 0 and 8052 = 0x7FFF,
neither documented, and those originals could not be written back. And a
limitation that is on is a site's grid setting: lifting it to 100 %, even for
a readback, is not this test's to do.

The words are the device's own: 8028 reads 0x55 for off where V1.0.2 says 0
(evcc, and the units read here), so both pairs are known and a write uses the
pair the device read. Never written: the EMS mode and the forced charge
(8024-8026), the VPP heartbeat (8033), start/stop (8047, the whole system),
the charger (8048-8050).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import Any

from ..addresses import reg
from ..capability_test.documented import (
    CONFIRMED,
    INCONCLUSIVE,
    NO_EFFECT,
    Check,
    Control,
    Port,
    Sample,
    Table,
    Verdict,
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


#: Export under this is too little to judge a cap against: half of it is
#: within what a passing cloud or a kettle does.
EXPORT_FLOOR_W = 1000

#: How close to the cap export has to settle: a share of the rated power.
EFFECT_TOLERANCE = 0.03

#: The lowest ratio the effect writes, in 0.1 %: never a cap at nothing.
LOWEST_RATIO = 50


def _exporting(sample_: Sample) -> str | None:
    """Why the house is not exporting enough to judge a cap against, or None."""
    inverter = sample_.get("inverter_w")
    load = sample_.get("load_w")
    grid = sample_.get("grid_w")
    if inverter is None or load is None or grid is None or not sample_.get("rated_w"):
        return "the system's power did not read"
    if inverter - load < EXPORT_FLOOR_W or abs(grid) < EXPORT_FLOOR_W:
        return (
            f"not exporting {EXPORT_FLOOR_W} W: the inverters make {inverter} W, "
            f"the house uses {load} W, the grid carries {grid} W"
        )
    return None


def _half_of_export(snapshot: Mapping[str, int], before: Sample) -> int | None:
    """Return a feed-in ratio near half of what the house exports now.

    None, writing nothing, unless the limitation reads off in a documented
    encoding and the ratio a documented value, as for the readbacks.
    """
    if _full_while_off(FEED_IN_SWITCH, FEED_IN_RATIO)(snapshot, before) is None:
        return None
    rated = before.get("rated_w") or 0
    if rated <= 0:
        return None
    share = int(abs(before.get("grid_w", 0)) / rated * 1000 / 2)
    return max(LOWEST_RATIO, min(FULL - 1, share))


def _capped(
    before: Sequence[Sample], after: Sequence[Sample], written: Mapping[str, int]
) -> Verdict:
    """Judge the grid power's size against the cap written, over the last third."""
    rated = before[0].get("rated_w") or 0
    cap_w = written[FEED_IN_RATIO.name] / 1000 * rated
    tolerance = EFFECT_TOLERANCE * rated
    tail = after[-max(1, len(after) // 3) :]
    grids = [s.get("grid_w") for s in tail]
    if not grids or any(not isinstance(g, int) for g in grids):
        return Verdict(INCONCLUSIVE, "the grid power did not read")
    start = before[0].get("grid_w", 0)
    sizes = [abs(g) for g in grids]  # type: ignore[arg-type]
    sign = "negative" if start < 0 else "positive"
    detail = (
        f"grid {start} W before (export reads {sign}), "
        f"{grids[-1]} W after a cap of {written[FEED_IN_RATIO.name] / 10:g} % "
        f"({cap_w:.0f} W)"
    )
    if all(size <= cap_w + tolerance for size in sizes):
        return Verdict(CONFIRMED, detail)
    if all(size >= abs(start) - tolerance for size in sizes):
        return Verdict(NO_EFFECT, detail)
    # Fell, but not under the cap: the sun or the cap, not told apart.
    return Verdict(INCONCLUSIVE, detail)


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
    """Read what the system is doing: its rating and the power flows, in W.

    Input 8145 to 8160 in one read: the rated power (U32, 0.1 kW), then the
    inverters', the grid's and the load's power (S32, 0.01 kW), each low word
    first. Raises on a lost link, as a sample must. A value the document
    marks unavailable (0xFFFFFFFF unsigned, 0x7FFFFFFF signed) is None, as
    the register map decodes it, never a figure.
    """
    words = await port.read("input", reg(8145), 16)

    def u32(at: int, scale: int) -> int | None:
        value = words[at] | (words[at + 1] << 16)
        return None if value == 0xFFFFFFFF else value * scale

    def s32(at: int, scale: int) -> int | None:
        value = words[at] | (words[at + 1] << 16)
        if value == 0x7FFFFFFF:
            return None
        return (value - (1 << 32) if value & 0x80000000 else value) * scale

    return {
        "rated_w": u32(0, 100),
        "inverter_w": s32(10, 10),
        "grid_w": s32(12, 10),
        "load_w": s32(14, 10),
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
            name="feed_in_limitation_effect",
            gate=_exporting,
            writes=(
                Write(FEED_IN_RATIO, _half_of_export),
                switch(FEED_IN_SWITCH, True),
            ),
            effect=_capped,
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

#: The checks, by the consent each needs in the entry's options; both on
#: until switched off.
READBACK_CHECKS = frozenset(
    {"feed_in_limitation_readback", "active_power_limitation_readback"}
)
EFFECT_CHECKS = frozenset({"feed_in_limitation_effect"})

#: What auto repeat waits for. The iHomeManager is powered from the grid and
#: answers day and night, so a readback needs only a run; the effect needs the
#: house exporting, judged on the last poll, as the check's own gate judges.
NEEDS: dict[str, tuple[str, Callable[[Sample], bool]]] = {
    **{name: ("a run", lambda _sample: True) for name in READBACK_CHECKS},
    "feed_in_limitation_effect": (
        f"the house exporting over {EXPORT_FLOOR_W} W",
        lambda s: _exporting(s) is None,
    ),
}


def firmware_key(device: Any) -> str:
    """Return what the evidence is kept for: the application software version."""
    return str(getattr(device, "software_version", None) or "unknown")
