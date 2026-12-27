"""The words a run reports in, and the arithmetic that picks one."""

from __future__ import annotations

from collections.abc import Sequence
import math

# One word per outcome, and each one names a different next step. The vocabulary
# is the report; a caller that has to interpret a boolean has been given less
# than was measured.

MATCH = "matched"
SCALED = "off by a clean decade"
SLOPE_WRONG = "two points, wrong slope"
OFF_BY = "off by something else"
CLAMPED = "the device clamped it"
REFUSED = "refused with an exception"
UNCHANGED = "the device kept its old value"
DROPPED = "the link dropped"
SKIPPED = "not run"

CONFIRMED = "the inverter did as it was told"
EFFECT_SCALED = "the inverter acted on a value off by a decade"
SIGN_INVERTED = "right magnitude, wrong direction"
NO_EFFECT = "nothing measurable happened"
INCONCLUSIVE = "could not tell"

#: Why something was skipped. A skip is a recorded non-result, never a pass.
OUT_OF_TIME = "out of time"
STOPPED = "stopped by the owner"
NOT_CAPABLE = "the device does not have it"
UNSAFE_STATE = "the house was in no state for it"
USER_DECLINED = "not asked for"
NO_BOUNDS = "its bounds could not be resolved"
NO_SNAPSHOT = "its current value could not be read"
#: A WiNet-S answers a read that starts on a register it tracks from its own
#: copy, and that copy can hold a word the inverter never did.
TWO_ANSWERS = "the WiNet-S gave two different values for it"
#: The read that held the cable's word at both houses measured is the dump's
#: block. Without it, the other two can agree on one made-up word.
UNCHECKED = "the WiNet-S's value for it could not be checked"

#: Ends a skip note that no moment of the day will change, so that auto
#: repeat never waits for it (`ledger.NEEDS_LEAVE`).
UNCURABLE = "which waiting cannot change"

#: Why a control is left out of a run although it read and has bounds: the
#: house's own value lies outside them, and the device refused that value
#: written back to itself, so a restore could not put it back. At gerd's
#: SH8.0RT on P022 13052 held 10000 W, above the 8000 W an 8 kW model takes;
#: the run wrote it, could not restore it, and ended with exit 5.
UNRESTORABLE = (
    "not written: the house's own value is one the device does not take "
    "back now, so a restore could not return it"
)

#: Why a readback through a WiNet-S that showed the old value settles nothing:
#: the dongle answers with the word it held before it forwarded the write. No
#: moment of the day makes that answer fresh, so auto repeat does not wait for
#: it. `readback` records it so, and `ledger.fold` reads kept runs the same way.
STALE_READBACK = (
    "a WiNet-S answered with the value it held before the write, which says "
    "nothing about whether the register took it; only a readback over a "
    f"cable can tell, {UNCURABLE}"
)

#: Why a write refused through a link not known to be the inverter's own port
#: settles nothing: a busy WiNet-S answers 0x04 to writes it would take, and
#: one it refused has landed (wiki: does-a-busy-winet-s-refuse-with-0x04). So
#: the readback and the write-path checks record it "could not tell", as the
#: behavioural checks do, and auto repeat's three tries end the wait
#: (`attempts.MAX_ATTEMPTS`). A cable's refusal is the device's answer.
DONGLE_REFUSAL = (
    "refused through a link not known to be the inverter's own port, where a "
    "busy WiNet-S refuses writes it would take, so the refusal says nothing "
    "about the register"
)

#: Why a 13074 readback that came back a decade off settles nothing when the
#: export limit's write scale was not determined, in a run kept from before
#: runs stopped guessing (`records.BLOCK_SCHEMA`): the run wrote its own guess,
#: the word divided by ten, so a 1:1 firmware -- or a WiNet-S echoing the word
#: it forwarded -- reads back exactly that guess. The probe declines where the
#: house's own limit leaves it no word to ask with (0 W at BiergitKraft's SH10T,
#: 2026-11-21), and no moment of the day changes the house's setting.
#: `ledger.fold` reads kept runs so.
UNDETERMINED_SCALE = (
    "the export limit's write scale was not determined, so the run wrote its "
    "own guess, a tenth of the watts, and a readback a decade off is that guess "
    "coming back; a house holding a limit the scale probe can ask with can "
    f"tell, {UNCURABLE}"
)

#: Why 13074 is not written while its write scale is not known: a firmware
#: either multiplies the word by ten or stores it as handed, and a limit
#: written at a guess lands a decade off -- through a WiNet-S unseen, the
#: restore's word included. The probe declines at ordinary limits too, 500 W
#: of 10 kW among them (`export_scale.choose`); the factor measured on the
#: exact firmware is used then (`export_scale.fallback`).
SCALE_UNKNOWN = (
    "not written: the export limit's write scale is not known on this "
    "firmware, and a limit written at a guessed one lands a decade off"
)

#: Which side a finding implicates, when it can be told.
LIBRARY = "library"
DEVICE = "device"

# -- exit codes --------------------------------------------------------------

CODES = {
    0: "every planned check ran and every readback matched",
    1: "nothing ran -- could not connect, or could not identify the device",
    2: "this cannot run here -- another client is polling, wrong device, "
    "inverter not running, or no PV and --allow-dark was not given",
    3: "ran, but checks were skipped or inconclusive",
    4: "a scale finding: at least one value came back off by a decade",
    5: "something was not restored, or the inverter may still be stopped",
}

#: What a dry run's 0 means. Code 0's own sentence -- "every planned check
#: ran and every readback matched" -- is false for a run that wrote nothing,
#: and a dry run printed it. 0 stays the code, because "the plan resolved" is
#: the success a dry run exists to report.
DRY_RUN_MEANS = "dry run: the plan resolved, and nothing was written"

#: Worst last. Note where 4 sits: a run that found a decade error is a
#: **successful** run -- it found the thing it exists to find -- so it ranks
#: below the codes that mean nothing was measured. 5 outranks everything,
#: because it is the only code where the house is left changed.
SEVERITY = (0, 3, 4, 1, 2, 5)


# -- telling a decade error from a rounding ----------------------------------

DECADES = (10.0, 0.1, 100.0, 0.01)


def classify_ratio(observed: float, expected: float) -> tuple[str, float | None]:
    """Say whether `observed` is `expected` off by a whole decade.

    Quantised first, and that ordering is the whole subtlety. These registers
    hold small integers, and a decade below an expected 7 is **1**, not 0.7 --
    the device rounded, because a register cannot hold a fraction. A ratio test
    on those two numbers gives 0.143 and a logarithm gives -0.845, neither of
    them anywhere near a decade, so a purely multiplicative test reports the
    clearest possible finding as "off by something else".

    The logarithm is still worth keeping for large raws, where quantisation is
    invisible and a device might be off by a decade *and* a little.
    """
    if expected == 0 or observed == 0:
        return (MATCH if observed == expected else OFF_BY), None
    for decade in DECADES:
        if observed == round(expected * decade):
            return SCALED, decade
    exponent = math.log10(abs(observed) / abs(expected))
    nearest = round(exponent)
    if nearest != 0 and abs(exponent - nearest) < 0.02:
        return SCALED, 10.0**nearest
    if observed == expected:
        return MATCH, 1.0
    return OFF_BY, observed / expected


# -- statistics over a sky that will not sit still ---------------------------


def median(values: Sequence[float]) -> float:
    """Return the middle value, where a mean would be the obvious choice.

    PV output is not noisy in the way a mean assumes. A cloud edge is a step
    change and the maximum-power-point search is a spike, so a window of ten
    samples routinely contains two or three values that belong to a different
    world from the other seven. A median of ten survives four of them; a mean
    survives none, and the failure is silent -- it returns a number.
    """
    if not values:
        raise ValueError("no samples")
    ordered = sorted(values)
    middle = len(ordered) // 2
    if len(ordered) % 2:
        return float(ordered[middle])
    return (ordered[middle - 1] + ordered[middle]) / 2.0


def mad(values: Sequence[float]) -> float:
    """Median absolute deviation: spread, measured the way the centre was.

    Reported raw rather than scaled to a standard deviation. It is used as a
    threshold, not as a distribution parameter, and multiplying it by 1.4826
    would only imply a normality that a cloudy afternoon does not have.
    """
    if not values:
        raise ValueError("no samples")
    centre = median(values)
    return median([abs(value - centre) for value in values])
