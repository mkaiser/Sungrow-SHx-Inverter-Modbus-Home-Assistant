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
  power (8157) has to settle at or under it, and to come back over it once both
  are put back, which a cloud or a kettle would not do. **8157's sign is not
  documented**, so the check runs only where the inverters make more than the
  house uses (8155 against 8159) and the grid carries over the floor: export,
  whichever sign it has, and the same sign is export for the rest of the check.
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
pair the device read. Never written: the VPP heartbeat (8033), start/stop
(8047, the whole system), the charger (8048-8050).

**`forced_charge` and `forced_discharge`**, only with the owner's leave, off
until given: they take over the whole house's energy management for a minute
each. In self-consumption 8025 and 8026 held stop and 0 for six hours while the
battery moved (kev-wegn's recording), so they are settings there that can be put
back; another unit read discharge at 6.8 kW in self-consumption, and there
nothing is written:

* they run only from self-consumption (8024 = 1) with the command at stop;
* the power and the command are written and read back **before** the mode, so
  a pair that moves by itself fails its readback while nothing is forced;
* the mode goes back first, then the command and the power.

The battery's sign (8161) is not documented, so the checks judge its size, and
the direction by the inverters' output (8155), which falls when the battery
charges and rises when it discharges.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import Any

from modbus_connection import ModbusExceptionError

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
    """Judge the export against the cap written, over the last third."""
    rated = before[0].get("rated_w") or 0
    cap_w = written[FEED_IN_RATIO.name] / 1000 * rated
    tolerance = EFFECT_TOLERANCE * rated
    exports = _exports(before, after)
    if exports is None:
        return Verdict(INCONCLUSIVE, "the grid power did not read")
    start = before[0].get("grid_w", 0)
    sign = "negative" if start < 0 else "positive"
    detail = (
        f"grid {start} W before (export reads {sign}), "
        f"{after[-1]['grid_w']} W after a cap of "
        f"{written[FEED_IN_RATIO.name] / 10:g} % ({cap_w:.0f} W)"
    )
    if all(export <= cap_w + tolerance for export in exports):
        return Verdict(CONFIRMED, detail)
    if all(export >= abs(start) - tolerance for export in exports):
        return Verdict(NO_EFFECT, detail)
    # Fell, but not under the cap: the sun or the cap, not told apart.
    return Verdict(INCONCLUSIVE, detail)


def _exports(before: Sequence[Sample], samples: Sequence[Sample]) -> list[int] | None:
    """Return the export over the last third of a watch, or None if unread.

    In the direction the grid power had before, which was export: what the
    house then draws from the grid is negative, not export of the same size.
    """
    direction = -1 if before[0].get("grid_w", 0) < 0 else 1
    grids: list[Any] = [s.get("grid_w") for s in samples[-max(1, len(samples) // 3) :]]
    if not grids or any(not isinstance(g, int) for g in grids):
        return None
    return [direction * g for g in grids]


def _came_back(
    before: Sequence[Sample], lifted: Sequence[Sample], written: Mapping[str, int]
) -> str | None:
    """Why the export did not rise over the cap again once it was lifted, or None.

    Under the cap and over it again with the restore is the cap; under it and
    staying there is as likely a cloud, or something the house switched on.
    """
    rated = before[0].get("rated_w") or 0
    margin = (written[FEED_IN_RATIO.name] / 1000 + EFFECT_TOLERANCE) * rated
    exports = _exports(before, lifted)
    if exports is None:
        return "the grid power did not read after the restore"
    if max(exports) > margin:
        return None
    return (
        f"the export stayed at {exports[-1]} W after the restore, not over "
        f"{margin:.0f} W: the sun or the house may have moved, not the cap"
    )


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


#: The checks, by the consent each needs in the entry's options: these on
#: until switched off, `FORCED_CHARGE_CHECKS` off until switched on.
READBACK_CHECKS = frozenset(
    {"feed_in_limitation_readback", "active_power_limitation_readback"}
)
EFFECT_CHECKS = frozenset({"feed_in_limitation_effect"})
FORCED_CHARGE_CHECKS = frozenset({"forced_charge", "forced_discharge"})


def firmware_key(device: Any) -> str:
    """Return what the evidence is kept for: the application software version."""
    return str(getattr(device, "software_version", None) or "unknown")


# -- the forced charge and discharge (module docstring) --------------------------

SELF_CONSUMPTION = 1
COMPULSORY = 5
CHARGE = 0xAA
DISCHARGE = 0xBB
STOP = 0xCC

#: The whole system's energy management, so it goes back before anything else.
EMS_MODE = Control("ems_mode", reg(8024), low=1, high=5, restore_rank=-1)
CHARGE_COMMAND = Control("charge_command", reg(8025), low=CHARGE, high=STOP)
#: 0.1 kW, U32, up to 8149; a check asks for `FORCED_W` at most.
CHARGE_POWER = Control("charge_power", reg(8026), words=2)

#: What a check asks of the battery, or what it allows now if that is less.
FORCED_W = 2000
#: Under this the battery allows too little to tell a command from the house.
FORCED_FLOOR_W = 1000
#: The battery level a forced charge or discharge is tried between, in %.
FORCED_LEVELS = (20.0, 90.0)
#: How close to the power asked the battery has to settle.
FORCED_TOLERANCE = 0.2
#: A system, its inverter and its battery take longer to follow than a cap.
FORCED_SETTLE = 60.0


async def forced_sample(port: Port) -> dict[str, Any]:
    """Read `sample`, the battery and the mode: what a forced charge is judged by.

    Input 8151 to 8163, then holding 8024 to 8033. The limits (8151, 8153) are
    what the battery takes or gives now: 8153 read 0 at 10 %. A block the unit
    answers with an exception is left out, so that only the checks needing it
    are skipped; a lost link raises.
    """
    out = await sample(port)
    try:
        words = await port.read("input", reg(8151), 13)
        settings = await port.read("holding", reg(8024), 10)
    except ModbusExceptionError:
        return out
    raw = words[10] | (words[11] << 16)
    power = None
    if raw != 0x7FFFFFFF:
        power = (raw - (1 << 32) if raw & 0x80000000 else raw) * 10

    def unsigned(word: int, scale: float) -> float | None:
        return None if word == 0xFFFF else word * scale

    return {
        **out,
        "charge_limit_w": unsigned(words[0], 100),
        "discharge_limit_w": unsigned(words[2], 100),
        "battery_w": power,
        "battery_level": unsigned(words[12], 0.1),
        "ems_mode": settings[0],
        "heartbeat_s": settings[9],
    }


def _asked_w(sample_: Sample, limit: str) -> int:
    """Return what a check asks of the battery, in whole 0.1 kW; 0 if unread."""
    return int(min(FORCED_W, sample_.get(limit) or 0)) // 100 * 100


def _forcible(limit: str) -> Callable[[Sample], str | None]:
    """Return the gate of a check that asks up to `limit` of the battery."""

    def gate(sample_: Sample) -> str | None:
        level = sample_.get("battery_level")
        power = sample_.get("battery_w")
        if level is None or power is None or sample_.get("inverter_w") is None:
            return "the battery or the inverters did not read"
        low, high = FORCED_LEVELS
        if not low <= level <= high:
            return f"the battery is at {level:g} %, not between {low:g} and {high:g} %"
        asked = _asked_w(sample_, limit)
        if asked < FORCED_FLOOR_W:
            return f"the battery allows {asked} W now, under {FORCED_FLOOR_W} W"
        # Under half, whichever way it flows, so both its size and the
        # inverters' output have to move by at least the other half.
        if abs(power) > asked / 2:
            return f"the battery moves {abs(power)} W already, over half of {asked} W"
        return None

    return gate


def _from_rest(
    value: Callable[[Sample], int],
) -> Callable[[Mapping[str, int], Sample], int | None]:
    """Return a write made only from self-consumption with the command at stop."""

    def choose(snapshot: Mapping[str, int], before: Sample) -> int | None:
        if snapshot[EMS_MODE.name] != SELF_CONSUMPTION:
            return None
        if snapshot[CHARGE_COMMAND.name] != STOP:
            return None
        return value(before)

    return choose


def _followed(
    direction: int,
) -> Callable[[Sequence[Sample], Sequence[Sample], Mapping[str, int]], Verdict]:
    """Judge the battery against the power asked, over the last third.

    `direction` is the inverters' output's: -1 for a charge, 1 for a discharge.
    """

    def judge(
        before: Sequence[Sample], after: Sequence[Sample], written: Mapping[str, int]
    ) -> Verdict:
        asked = written[CHARGE_POWER.name] * 100
        tail = after[-max(1, len(after) // 3) :]
        batteries: list[Any] = [s.get("battery_w") for s in tail]
        inverters: list[Any] = [s.get("inverter_w") for s in tail]
        if any(not isinstance(v, int) for v in (*batteries, *inverters)):
            return Verdict(INCONCLUSIVE, "the battery or the inverters did not read")
        start = before[0]["battery_w"]
        moved = [direction * (v - before[0]["inverter_w"]) for v in inverters]
        detail = (
            f"battery {start} W before, {batteries[-1]} W after asking {asked} W; "
            f"inverters {before[0]['inverter_w']} W, then {inverters[-1]} W; "
            f"heartbeat {before[0].get('heartbeat_s')} s, "
            f"then {after[-1].get('heartbeat_s')} s"
        )
        if any(s.get("ems_mode") != COMPULSORY for s in after):
            return Verdict(INCONCLUSIVE, f"compulsory mode did not hold; {detail}")
        tolerance = FORCED_TOLERANCE * asked
        if all(abs(abs(v) - asked) <= tolerance for v in batteries):
            if all(m >= asked / 2 - tolerance for m in moved):
                return Verdict(CONFIRMED, detail)
            # The right size, the direction not shown: the sun may have moved.
            return Verdict(INCONCLUSIVE, detail)
        if all(abs(v - start) <= tolerance for v in batteries):
            return Verdict(NO_EFFECT, detail)
        return Verdict(INCONCLUSIVE, detail)

    return judge


def _let_go(
    _before: Sequence[Sample], lifted: Sequence[Sample], written: Mapping[str, int]
) -> str | None:
    """Why the battery is not seen back under the house's own control, or None."""
    asked = written[CHARGE_POWER.name] * 100
    last = lifted[-1].get("battery_w")
    if not isinstance(last, int):
        return "the battery did not read after the restore"
    if abs(abs(last) - asked) <= FORCED_TOLERANCE * asked:
        return f"the battery still moves {last} W after the restore"
    return None


def _forced(name: str, command: int, limit: str, direction: int) -> Check:
    return Check(
        name=name,
        gate=_forcible(limit),
        # The mode last: until then the other two force nothing.
        writes=(
            Write(CHARGE_POWER, _from_rest(lambda s: _asked_w(s, limit) // 100)),
            Write(CHARGE_COMMAND, _from_rest(lambda _s: command)),
            Write(EMS_MODE, _from_rest(lambda _s: COMPULSORY)),
        ),
        effect=_followed(direction),
        released=_let_go,
        settle=FORCED_SETTLE,
    )


TABLE = Table(
    device="iHomeManager",
    sample=forced_sample,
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
            released=_came_back,
        ),
        Check(
            name="active_power_limitation_readback",
            writes=(
                Write(ACTIVE_RATIO, _full_while_off(ACTIVE_SWITCH, ACTIVE_RATIO)),
                switch(ACTIVE_SWITCH, True),
            ),
        ),
        _forced("forced_charge", CHARGE, "charge_limit_w", -1),
        _forced("forced_discharge", DISCHARGE, "discharge_limit_w", 1),
    ),
)

#: What auto repeat waits for. The iHomeManager is powered from the grid and
#: answers day and night, so a readback needs only a run; the effect needs the
#: house exporting, judged on the last poll, as the check's own gate judges.
NEEDS: dict[str, tuple[str, Callable[[Sample], bool]]] = {
    **{name: ("a run", lambda _sample: True) for name in READBACK_CHECKS},
    "feed_in_limitation_effect": (
        f"the house exporting over {EXPORT_FLOOR_W} W",
        lambda s: _exporting(s) is None,
    ),
    "forced_charge": (
        "a battery at 20-90 % that can take 1 kW and is near rest",
        lambda s: _forcible("charge_limit_w")(s) is None,
    ),
    "forced_discharge": (
        "a battery at 20-90 % that can give 1 kW and is near rest",
        lambda s: _forcible("discharge_limit_w")(s) is None,
    ),
}
