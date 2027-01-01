"""Which way this inverter's firmware writes register 13074, asked without changing it.

Register 13074, the export power limit, reads in watts everywhere it has been
measured. Its **write** side differs between firmwares:

* every SH-RT B001 firmware measured (P020, P022, P023) multiplies the word
  it is handed by ten before storing it -- write 60, hold 600;
* `01011.95.03`, and the SH-RS, SH-T and MG firmware measured, store the word
  as handed -- write 60, hold 60.

The wiki's `register-13074` page has the houses behind each.
Dividing every write by ten is right on the first and sets a tenth of what was
asked on the second. Nothing any register reports tells the two apart. This
asks the inverter instead.

**The probe changes nothing, on either firmware, by construction.** Two facts
make that possible: the multiply happens *before* the range check, and a
refused write leaves the register as it was. So write a word that is a no-op
under one reading and out of range under the other:

* **Probe A** writes the word the register already holds, `held`. Stored as
  handed it is a no-op. Multiplied it becomes `10 * held`, which this chooses
  only when that is above the maximum (and still out of range if the firmware
  wraps it to 16 bits), so the write is refused and nothing moves.
  Accepted means 1:1; refused means times ten.
* **Probe B** writes `held / 10`, when `held` is a multiple of ten. Multiplied
  it is `held` again, a no-op. Stored as handed it is `held / 10`, which this
  chooses only when that is below the minimum, so it is refused.
  Accepted means times ten; refused means 1:1.

At most one word is written. The answer comes from **whether the write was
refused**, not from a readback -- which matters, because a WiNet-S answers a
readback from a stale cache, while the refusal is the inverter's own reply.
Measured at bar12: a write the firmware multiplied out of range came back as
exception 0x04 through the dongle.

A caller about to set a new limit has a third word, and passes it as `target`:

* **Probe C** writes the limit asked for, where ten times that is out of range
  and feed-in limitation is on. Stored as handed it is the limit the caller
  wanted; multiplied it is refused, and nothing moves. It is the one probe
  that may move the register, and only to `target`.

Where no probe is safe, nothing is written and the answer is
`None`, with the reason. That is not rare. A zero-export house holds 0 with a
minimum of 0, where no word is refused under either reading. And while feed-in
limitation is **off** the register ignores every write without an exception,
so a refusal cannot happen and an acceptance means nothing; the probe needs
the mode on. Lifting it is a separate permission (`lift_mode`), granted only
where the limit already held is at least the inverter's maximum -- a cap that
high caps nothing, so switching it on curtails nobody.

The register is read once more afterwards, and if it moved -- which the
construction says it cannot -- it is put back, checked by reading, and the
result says so. A probe that a wrong model could leave a house changed by is the
thing the capability test's restore rules exist to prevent.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import Any, Protocol

from modbus_connection import (
    IllegalDataValueError,
    ModbusError,
    ServerDeviceFailureError,
)

from ..addresses import Address, field_address
from ..const import MODE_ENABLED

#: What a multiplying firmware does to a written word.
MULTIPLIER = 10

#: Feed-in limitation on, as register 13087 holds it. The probe never writes
#: "off": it puts back whatever word it found.
MODE_ON = MODE_ENABLED

#: The refusals that mean "out of range". Measured as 0x04 at three houses;
#: 0x03 is what the specification says an illegal value should be, so both
#: are accepted. Any other exception -- 0x06 busy, above all -- settles
#: nothing.
OUT_OF_RANGE = (IllegalDataValueError, ServerDeviceFailureError)

#: How many times a refusal is asked before it is believed, and the pause
#: between asks. A WiNet-S other clients poll answers 0x04 to about half of
#: what it answers alone (`model.SETTLES_NOTHING`), and a false refusal stores
#: the wrong factor: on a 1:1 firmware, a tenth of every limit asked for. An
#: acceptance cannot be faked, and the word changes nothing on either
#: firmware, so asking again is free.
ASKS = 3
ASK_PAUSE = 1.5

LIMIT = field_address("export_power_limit")
MODE = field_address("export_power_limit_mode_raw")
MINIMUM = field_address("export_power_limit_min")
MAXIMUM = field_address("export_power_limit_max")

#: The bounds registers count in tens of watts; 13074 itself in watts.
BOUNDS_UNITS_PER_COUNT = 10


class Device(Protocol):
    """What the probe needs: `SungrowInverter` has both."""

    async def async_read(self, where: Address) -> list[int]:
        """Read one named block, raising on failure."""

    async def async_write_word(self, address: int, word: int) -> None:
        """Write one raw holding word, raising on failure."""


@dataclass(frozen=True)
class Plan:
    """The one word to write, and what each answer to it would mean."""

    word: int
    if_accepted: int
    """`write_units_per_count` if the write is accepted: 1 or 10."""
    if_refused: int
    """`write_units_per_count` if it is refused out of range."""
    why: str


@dataclass(frozen=True)
class Result:
    """What the probe found, and what it did to find it."""

    write_units_per_count: int | None
    """10 for a multiplying firmware, 1 for one that stores the word, None
    when the probe could not safely ask."""
    reason: str
    held: int | None = None
    wrote: int | None = None
    response: str | None = None
    mode_lifted: bool = False
    left_changed: bool = False
    """True if the register moved and could not be put back, or could not be
    read after the write. The one outcome that may leave a house different
    from how it was found."""
    mode: int | None = None
    """What 13087 held when the probe read it: `MODE_ON`, or off."""


#: The version of the block `document` returns.
BLOCK_SCHEMA = 1

#: What each `write_units_per_count` means, in the words a report prints.
ANSWERS: dict[int | None, str] = {
    MULTIPLIER: "multiplies a written word by ten",
    1: "stores a written word as handed",
    None: "not determined",
}


def document(result: Result) -> dict[str, Any]:
    """Return the publishable block: the answer, and the one write behind it.

    Anonymous by construction, like the capability test's block: the held limit
    in watts, the word written, the inverter's reply. The diagnosis it is
    merged into already says which transport carried it, which matters less
    here than anywhere: the answer is the refusal, and a WiNet-S forwards that.
    """
    return {
        "schema": BLOCK_SCHEMA,
        "write_units_per_count": result.write_units_per_count,
        "answer": ANSWERS[result.write_units_per_count],
        "held_w": result.held,
        "wrote": result.wrote,
        "response": result.response,
        "mode_lifted": result.mode_lifted,
        "left_changed": result.left_changed,
        "reason": result.reason,
    }


def _refused_multiplied(watts: int, minimum: int, maximum: int) -> bool:
    """Whether a multiplying firmware refuses this word, wrapped or not."""
    multiplied = watts * MULTIPLIER
    wrapped = multiplied % 0x10000
    return not (minimum <= multiplied <= maximum or minimum <= wrapped <= maximum)


def choose_target(target: int, minimum: int, maximum: int) -> Plan | None:
    """Return the plan that asks with the limit wanted, or None if it cannot."""
    if not minimum <= target <= maximum or not _refused_multiplied(
        target, minimum, maximum
    ):
        return None
    return Plan(
        word=target,
        if_accepted=1,
        if_refused=MULTIPLIER,
        why=(
            f"writing the wanted {target} sets it if stored as handed, and is "
            f"{target * MULTIPLIER} W -- above the {maximum} W maximum -- if "
            "multiplied, which is refused"
        ),
    )


def choose(held: int, minimum: int, maximum: int) -> Plan | str:
    """Return the word that asks safely, or why there is none.

    Pure, so every case can be asserted without a device. Bounds are in
    watts, as `held` is.
    """
    if not minimum <= held <= maximum:
        return (
            f"the register holds {held} W, outside its own bounds "
            f"{minimum}-{maximum} W, so neither reading of a write can be trusted"
        )

    multiplied = held * MULTIPLIER
    if _refused_multiplied(held, minimum, maximum):
        return Plan(
            word=held,
            if_accepted=1,
            if_refused=MULTIPLIER,
            why=(
                f"writing the held {held} back is a no-op if stored as handed, "
                f"and {multiplied} W -- above the {maximum} W maximum -- if "
                "multiplied, which is refused"
            ),
        )

    if held % MULTIPLIER == 0 and held // MULTIPLIER < minimum:
        tenth = held // MULTIPLIER
        return Plan(
            word=tenth,
            if_accepted=MULTIPLIER,
            if_refused=1,
            why=(
                f"writing {tenth} is {held} again if multiplied, a no-op, and "
                f"{tenth} W -- below the {minimum} W minimum -- if stored as "
                "handed, which is refused"
            ),
        )

    return (
        f"at {held} W with bounds {minimum}-{maximum} W, every word that "
        "would tell the two firmwares apart is accepted by one of them as a "
        "new limit, so asking would change it"
    )


def word_for(watts: float, write_units_per_count: int) -> int:
    """Return the raw word that sets `watts` on a firmware with this factor.

    The one piece of arithmetic a caller needs once `async_probe` has
    answered. Rounded, not truncated: 1255 W on a multiplying firmware is
    word 126, not 125.
    """
    return round(float(watts) / write_units_per_count)


#: The factor measured on each firmware, for a write the probe cannot ask
#: about. Matched exactly against either firmware string (2582, 13250), as
#: `capabilities.CONFIRMED_ON_FIRMWARE` is, because the factor follows the
#: firmware and a neighbouring version is unmeasured, not implied (#763). Each
#: entry is a refusal or an acceptance the probe or the capability test saw, or
#: a watched cap; the houses are on the wiki's `register-13074` page, which
#: `tests/test_export_scale.py` holds every key to.
WRITE_SCALE_ON_FIRMWARE: dict[str, int] = {
    # SH-RT on B001: mkaiser, bar12, gerd, peter-sm, fwitten since P023,
    # firetribe and an anonymous SH10RT, refused out of range and watched.
    "SAPPHIRE-H_B001.V000.P020": MULTIPLIER,
    "SAPPHIRE-H_B001.V000.P022": MULTIPLIER,
    "SAPPHIRE-H_B001.V000.P023": MULTIPLIER,
    # SH-RT on the older numbering: fwitten's pair and swo14's cluster (95.03),
    # JP (51.04: the capability test's probe, 10000 W written back accepted).
    "SAPPHIRE-H_01011.95.03": 1,
    "SAPPHIRE-H_01011.51.04": 1,
    # SH-T: oliver-graf and GalKar (P071), Mike Grant (P067, a watched cap),
    # Omar (P041), WS (P073: the integration's own write, 1060 held for 1060),
    # jusmop (P069: the capability test's probe, 15000 W written back accepted).
    "PEARL-H_B000.V000.P067": 1,
    "PEARL-H_B000.V000.P069": 1,
    "PEARL-H_B000.V000.P071": 1,
    "PEARL-H_B000.V000.P073": 1,
    "PEARL-H_B001.V001.P041": 1,
    # SH-T on the older numbering, which has no 13250: an anonymous SH15T
    # (01.30) and brucesm's (01.31), the capability test's probe (15000 W
    # written back accepted).
    "PEARL-H_01011.01.30": 1,
    "PEARL-H_01011.01.31": 1,
    # SH-RS: bleughb (P057), Jam3s97 (P065), icefest (P066), adelin (P070).
    "SUNSTONE-H_B000.V002.P057": 1,
    "SUNSTONE-H_B000.V002.P065": 1,
    "SUNSTONE-H_B000.V001.P066": 1,
    "SUNSTONE-H_B000.V001.P070": 1,
    # MG: an anonymous MG6RL, the probe (6000 W written back accepted) and a
    # watched 1250 W cap. By 2582: its 13250 reads empty through the dongle.
    "BARITE-H_01011.01.21": 1,
}


def fallback(firmware: Iterable[str | None], mode: int | None) -> int | None:
    """Return the factor to write with when the probe did not answer, or None.

    The factor measured on this firmware first. Without one, feed-in
    limitation **off** writes the word as handed: on every firmware measured to
    multiply, a write is ignored while it is off, so nothing is lost there, and
    every firmware measured to store a write while off stores it as handed (P073,
    #817). With limitation on, or its state unread, there is no safe word, and
    None means the write is refused rather than a house's limit guessed a
    decade off.
    """
    for version in firmware:
        if version in WRITE_SCALE_ON_FIRMWARE:
            return WRITE_SCALE_ON_FIRMWARE[version]
    if mode is not None and mode != MODE_ON:
        return 1
    return None


#: Whatever a read or a write can raise that is not the device answering:
#: `ModbusError` (a refusal included), a timeout and a lost socket.
LOST = (ModbusError, TimeoutError, OSError)


async def _word(device: Device, where: Address) -> int:
    """Read one register's raw word."""
    return (await device.async_read(where))[0]


async def async_probe(
    device: Device,
    *,
    lift_mode: bool = False,
    dry_run: bool = False,
    target: int | None = None,
    on_write: Callable[[str], None] | None = None,
) -> Result:
    """Ask the inverter how it writes 13074, changing nothing.

    `target` is the limit, in watts, the caller is about to set. Given one,
    and only where no word leaves the register alone, it is asked with (probe
    C): the register then holds `held` or `target`, never anything else.

    `lift_mode` permits switching feed-in limitation on for the one write, and
    only where the held limit is at least the maximum -- see the module
    docstring. It is put back to the word it held immediately afterwards.
    `dry_run` reads everything, chooses, and writes nothing. `on_write` is
    called just before the first write, with a sentence naming what both
    registers held: a caller that is cancelled after it cannot learn
    `left_changed`, and must not report a house it knows nothing about as
    untouched.

    Raises when the reads that decide whether to write fail: then nothing
    has been written, and the caller is owed the real error rather than a
    `None` that looks like a considered answer. Once it has written, the lift
    of 13087 included, it returns: a read *after* the write that fails leaves
    the register's state unknown, which is reported as `left_changed`,
    because a house that may be different from how it was found has to be
    treated as one that is.
    """
    held = await _word(device, LIMIT)
    mode = await _word(device, MODE)
    minimum = await _word(device, MINIMUM) * BOUNDS_UNITS_PER_COUNT
    maximum = await _word(device, MAXIMUM) * BOUNDS_UNITS_PER_COUNT

    plan = choose(held, minimum, maximum)
    sets_target = False
    if isinstance(plan, str):
        wanted = (
            choose_target(target, minimum, maximum)
            if target is not None and mode == MODE_ON and minimum <= held <= maximum
            else None
        )
        if wanted is None:
            return Result(None, plan, held=held, mode=mode)
        plan, sets_target = wanted, True

    lift = False
    if mode != MODE_ON:
        if not lift_mode:
            return Result(
                None,
                f"feed-in limitation is off (13087 holds 0x{mode:02X}), and "
                "while it is off the register ignores every write without an "
                "exception, so no answer would mean anything",
                held=held,
                mode=mode,
            )
        if held < maximum:
            return Result(
                None,
                f"feed-in limitation is off, and switching it on would cap "
                f"export at the {held} W the register holds, below the "
                f"{maximum} W maximum -- that curtails a real house",
                held=held,
                mode=mode,
            )
        lift = True

    if dry_run:
        return Result(
            None,
            f"dry run: would write {plan.word}"
            + (" with feed-in limitation lifted" if lift else "")
            + f", because {plan.why}",
            held=held,
            wrote=None,
            mode_lifted=False,
            mode=mode,
        )

    if on_write is not None:
        on_write(
            f"13074 (export power limit) held {held} W and 13087 (feed-in "
            f"limitation) held 0x{mode:02X}."
        )
    lift_failed: str | None = None
    response, answer = "not written", None
    try:
        # Inside the `try`: a lift whose answer is lost may have landed, and
        # only the `finally` puts 13087 back.
        if lift:
            try:
                await device.async_write_word(MODE.address, MODE_ON)
            except LOST as err:
                lift_failed = f"{type(err).__name__}: {err}"
        if lift_failed is None:
            response, answer = await _ask(device, plan)
    finally:
        mode_back = not lift or await _restore_mode(device, mode)

    if lift_failed is not None:
        # Nothing was asked, but the lift went out: 13087 not read back at its
        # old word is a house left changed, and a raise would lose that.
        return Result(
            None,
            "feed-in limitation could not be switched on for the probe "
            f"({lift_failed}), so nothing was asked; "
            + (
                "it is as it was"
                if mode_back
                else f"it could not be put back to 0x{mode:02X}, so the house "
                f"may be capped at {held} W"
            ),
            held=held,
            mode_lifted=True,
            left_changed=not mode_back,
            mode=mode,
        )

    stuck = (
        ""
        if mode_back
        else (
            "; feed-in limitation was switched on for the probe and could not be "
            f"put back to 0x{mode:02X}"
        )
    )
    try:
        after = await _word(device, LIMIT)
    except LOST as err:
        return Result(
            None,
            f"the write was answered with {response}, and the read after it "
            f"failed ({type(err).__name__}: {err}), so what the register "
            f"holds now is not known; it held {held} W" + stuck,
            held=held,
            wrote=plan.word,
            response=response,
            mode_lifted=lift,
            left_changed=True,
            mode=mode,
        )
    left_changed = not mode_back
    if after != held and not (sets_target and answer == 1 and after == target):
        try:
            put_back = await _put_back(device, held, after, plan.word)
        except LOST:
            put_back = False
        # Either of the two registers left as it was not found is a change.
        left_changed = not put_back or not mode_back
        answer = None
        reason = (
            f"the register moved from {held} to {after}, which the construction "
            "says cannot happen, so this firmware is neither of the two known; "
            + ("it was put back" if put_back else "it could not be put back")
            + stuck
        )
    elif not mode_back:
        answer = None
        reason = (
            f"feed-in limitation was switched on for the probe and could not be "
            f"put back to 0x{mode:02X}: the house is still capped at {held} W"
        )
    elif answer is None:
        reason = f"the write was answered with {response}, which settles nothing"
    else:
        reason = f"this firmware {ANSWERS[answer]}: {response}, because {plan.why}"

    return Result(
        answer,
        reason,
        held=held,
        wrote=plan.word,
        response=response,
        mode_lifted=lift,
        left_changed=left_changed,
        mode=mode,
    )


async def _ask(device: Device, plan: Plan) -> tuple[str, int | None]:
    """Write the plan's word until it is accepted, or refused `ASKS` times.

    A refusal is believed only when every ask was refused and the device
    answered a read straight after each: a busy dongle refuses that read too.
    """
    refusals: list[str] = []
    for attempt in range(ASKS):
        if attempt:
            await asyncio.sleep(ASK_PAUSE)
        try:
            await device.async_write_word(LIMIT.address, plan.word)
        except OUT_OF_RANGE as err:
            refusals.append(f"0x{err.exception_code or 0:02X}")
        except LOST as err:
            # Busy, timed out or dropped: the write may have landed, so this
            # returns to the read and the put-back rather than raising past them.
            return f"{type(err).__name__}: {err}", None
        else:
            after = f" after {len(refusals)} refusal(s)" if refusals else ""
            return f"accepted{after}", plan.if_accepted
        try:
            await _word(device, LIMIT)
        except LOST as err:
            return (
                f"refused with {refusals[-1]}, and the read after it failed "
                f"({type(err).__name__}), so the refusal may be a busy link's"
            ), None
    return f"refused, exception {', '.join(refusals)}", plan.if_refused


async def _restore_mode(device: Device, mode: int) -> bool:
    """Put 13087 back to the word it held, and check it by reading.

    Twice, because while it is wrong the house is capped -- the one state of
    this probe that changes what a real installation does.
    """
    for _ in range(2):
        try:
            await device.async_write_word(MODE.address, mode)
            if await _word(device, MODE) == mode:
                return True
        except LOST:
            continue
    return False


async def _put_back(device: Device, held: int, now: int, wrote: int) -> bool:
    """Restore the held word, reading first, and say whether it is back.

    The factor is inferred from what the register did with the probe word --
    the one observation available -- and the write that would undo it under
    that factor is tried, then the raw word as a fallback. Checked by reading.
    """
    factor = now // wrote if wrote and now % wrote == 0 else 1
    candidates = [held // factor] if factor > 1 and held % factor == 0 else []
    candidates.append(held)
    for word in candidates:
        try:
            await device.async_write_word(LIMIT.address, word)
        except LOST:
            continue
        # A read that fails says nothing about the register: the next
        # candidate still goes out, and only a read of `held` is "back".
        try:
            if await _word(device, LIMIT) == held:
                return True
        except LOST:
            continue
    return False
