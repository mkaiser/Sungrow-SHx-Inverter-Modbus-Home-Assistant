"""What the capability test is: its budgets, probes, verdicts and results.

Everything here is data or a pure function. The steps that read and write
live beside it, one module per phase, and `engine.CapabilityTest` puts them
together; the package docstring says what the procedure is for.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field as dataclass_field
from datetime import datetime
import math
import time
from typing import Any, NamedTuple, Protocol

from ..hybrid_inverter.capabilities import Capability
from ..hybrid_inverter.derived import RUNNING_STATES

#: Bumped when the shape of the published `capability_test` block changes, not
#: when a driver does. Carried into the block so a reader of an old document
#: knows which fields to expect.
#:
#: 2 writes 13074 at the factor `export_scale` measured on this device, and
#: says so in `conditions.export_write_scale`. A block at 1 wrote it divided
#: by ten everywhere, so its 13074 row from a 1:1 firmware is a refusal of a
#: tenth of the probe value, not a finding about the register.
BLOCK_SCHEMA = 2

# -- budgets -----------------------------------------------------------------
#
# Ten minutes, spent deliberately. The phases below add to 480 rather than to
# 600, and the 120 seconds of slack is not an oversight: a phase budgeted to
# the cap is a phase that kills the run on a slow link and loses the findings
# it already had, which is the same reasoning as `blocks.NARROW_BUDGET`.
#
# Every deadline is absolute and computed once at the start, never
# cumulatively, so a preflight that overruns eats its own slack and never the
# readback's.

RUN_BUDGET = 600.0
PREFLIGHT_BUDGET = 45.0
READBACK_BUDGET = 180.0
EFFECT_BUDGET = 210.0
VERIFY_BUDGET = 45.0
RESTART_BUDGET = 300.0
PV_CUT_BUDGET = 180.0
"""Added to the behavioural phase only when the run may cut PV: a window
before, one during and one after, the ramp down before the second
(`PV_CUT_SETTLE`) and the MPPT search before the third (`PV_RECOVERY`)."""

# -- effect statistics -------------------------------------------------------
#
# Every threshold here exists because the input is the sky. See `_bracket`.

SAMPLE_INTERVAL = 2.0
"""Seconds between samples inside a window. Faster than any coordinator tier."""

WINDOW = 20.0
"""Seconds per window, so ten samples. A median of ten survives four outliers."""

SETTLE = 8.0
"""Seconds discarded after a write, before the window that measures it."""

PV_CUT_SETTLE = 35.0
"""Seconds discarded after `0xAA`, before the window that measures the cut.

The cut is a ramp, not a step. On fwitten's SH10RT-V112 (B001.V000.P023,
2026-10-29) DC power held for 6 s after the write and reached 0 W 20 s after
it. `SETTLE` put the window on the ramp: a median of 259 W against a 700 W
house, reported as nothing measurable. Twenty seconds plus margin for a
slower ramp at higher power."""

PV_RECOVERY = 75.0
"""Seconds discarded after PV is allowed again, before the window after.

The owner who found register 31211 measured PV back 30 to 60 s after `0x55`:
the inverter searches for the maximum power point again from scratch. A
`SETTLE` there would measure the search and call it drift."""

DRIFT_ABS_W = 150.0
DRIFT_FRACTION = 0.15
STABLE_MAD_W = 200.0
#: The timed windows (`Options.charge_window`, `Options.discharge_window`).
#: The inverter judges a window by its own clock, read from holding 5000-5005,
#: so the window is wide around now. The maintainer's SH10RT (P020,
#: 2026-11-01, sampled every 2 s) charged at 4499 W 4 s after the enable and
#: was back at 0 W 2 s after it was put back. The settle stays long, which
#: costs nothing once a start is judged by its bracket; the recovery is short,
#: because every second of it is a second for the house to move.
WINDOW_BUDGET = 300.0
WINDOW_SETTLE = 60.0
WINDOW_RECOVERY = 20.0
CHARGE_WINDOW_BEFORE = 5
"""Minutes the charging window starts before the inverter's now."""
CHARGE_WINDOW_AFTER = 20
"""Minutes it ends after: longer than the check, so it never ends mid-way."""
CHARGE_WINDOW_SOC_STEP = 10
"""Percent above the battery's level the window's target is set, so it has
something to charge towards and stops soon after if the restore fails."""
WINDOW_START_W = 300.0
"""Charge power a window must add to count as having started one.

Also what the window must stand above **both** its neighbours by for the start
to be judged by its bracket, ahead of drift, as a stop is by `STOP_BRACKET_W`.
Four charge windows on 2026-11-01 rose to a flat 3.6-4.5 kW, and two were
called inconclusive because the house moved after the window closed: 772 ->
4499 -> -245.5 W at mkaiser (P020), 2218 -> 4399.5 -> 1875 W at gerd (P022)."""

#: The import limit check (`Options.import_limit`): a forced charge, a window
#: to size the cap, then the bracket. The maintainer's SH10RT (P020,
#: 2026-11-07) held a new cap within 4-6 s both ways, 0-3 % above it.
IMPORT_LIMIT_BUDGET = 180.0
IMPORT_LIMIT_MIN_W = 300.0
"""The lowest cap the check commands. Meter noise is ~20 W, so the 25 %
tolerance around a cap this size still stands well clear of it."""
IMPORT_LIMIT_PROBE_WORDS = (0, 5001, 5000)
"""Words written once each, outside the forced charge, to record the range
the register takes: the SH10RS and the maintainer's SH10RT refuse 0 and 5001
with 0x04 and take 5000 (50.00 kW). Each is followed by the snapshot word."""

#: The EMS heartbeat check (`Options.ems_heartbeat`): a forced charge under
#: External EMS that nothing but register 13080 ends. Entering External EMS
#: starts the count at the inverter's own 20 s, so the word written is twice
#: that: a charge still running well past 20 s is what shows it was taken. At
#: mkaiser's SH10RT (P020, 2026-12-08 and 2026-12-14) a word of 60 ended the
#: charge 61 s after it was written.
EMS_HEARTBEAT_BUDGET = 120.0
EMS_HEARTBEAT_S = 40
EMS_HEARTBEAT_DEFAULT_S = 20
EMS_HEARTBEAT_HELD_S = 28.0
"""Seconds after the write a charge must still be running to count as held by
the word written, and by which one that was not has ended: the default's 20 s
and a few more for the battery to follow."""
EMS_HEARTBEAT_WATCH_S = 65.0
"""How long the charge is watched: the word, and 25 s for a battery, or a
dongle's reading of it, to follow."""

EFFECT_FLOOR_W = 200.0
SIGNIFICANCE = 3.0

# -- restore -----------------------------------------------------------------

SNAPSHOT_PAUSE = 1.0
"""Seconds between attempts at reading a control's before-state. Three
attempts, because on a link somebody else is polling the first one can simply
miss -- and a control whose before-state is not read is struck off the plan
for the whole run."""

RESTORE_ATTEMPTS = 5
RESTORE_PAUSE = 2.0
"""Five attempts, two seconds apart, sized for a link that drops between any
two steps rather than for one that works: a link lost *during a restore* is
measured, and it left a register at a probe value."""

# -- restart -----------------------------------------------------------------

#: How long to wait for a stopped state, and for generation after the start.
#:
#: Both measured at seconds (a stop in about 2, generation within 20), and
#: both given five minutes anyway: a link that drops while the inverter
#: switches can cost several 10 s request timeouts in a row, and a deadline
#: that expires on a machine doing as it was told reports a fault that is not
#: there.
RESTART_STOP_DEADLINE = 300.0
RESTART_DWELL = 10.0

#: How long to allow between the start command and a running state.
#:
#: **Measured, not guessed.** The reference SH10RT reported a stopped state 2
#: seconds after the stop command and took about four minutes to come back --
#: roughly two of those sitting in `0x0020 Starting`.
#:
#: **Twice as long in the dark.** With no PV, fwitten's SH10RT-V112 took 381
#: seconds and gerd's SH8.0RT-V112 369, against 197 and 180 in daylight;
#: at gerd's most of it in Standby before Starting, and the same 369 s from a
#: single start command as from five. Ten minutes is about one and
#: a half times the slowest measured, because the cost of waiting too long is
#: a slow diagnostic where the cost of waiting too little is telling somebody
#: their inverter is dead while it boots.
RESTART_RUNNING_DEADLINE = 600.0
RESTART_GENERATING_DEADLINE = 300.0
RESTART_POLL = 2.0

#: Seconds between `on_wait` calls while a restart is being waited out, so a
#: terminal shows a run that is alive through minutes of nothing to report.
WAIT_TICK = 10.0

#: How long to let a *stopped* inverter sit before sending the start again.
#:
#: Only a stopped one. An inverter that is `Starting` has taken the command and
#: is working on it, and re-sending into that is at best noise.
RESTART_RESEND_AFTER = 60.0

STOP_WORD = 0xCE
START_WORD = 0xCF
"""Register 13000, holding side. Table 4 of the specification, where the
register is Start/Stop; the input side of the same address is the running
state, which is why the writable field is `control.start_stop` and not
`running_state_raw`."""

#: Words in a running-state label that mean the inverter is not working.
#:
#: Derived from `derived.RUNNING_STATES` rather than typed out, and that is not
#: tidiness. **0x0000 means "Running"** -- the obvious guess, that zero means
#: off, is wrong and would have this procedure refuse to run on a healthy
#: inverter behind a dongle, then mistake a working one for a stopped one
#: during a restart. A list derived from the labels cannot drift from them,
#: and a new code added to the map is classified the moment it is named.
STOPPED_WORDS = ("stop", "standby", "shutdown", "uninitialized")
RUNNING_WORDS = ("running", "off-grid charge")

#: A state that is neither, and the wait has to recognise it.
#:
#: `0x0020 Starting` contains neither "stop" nor "running", so without its own
#: set it falls between both and a wait cannot tell a booting inverter from a
#: silent one. The reference SH10RT sits in it for minutes after a start
#: command; a wait that does not know it re-sends the command into a machine
#: already booting and then reports that it never came back.
STARTING_WORDS = ("starting",)

RUNNING_STATES_STOPPED = frozenset(
    code
    for code, label in RUNNING_STATES.items()
    if any(word in label.lower() for word in STOPPED_WORDS)
)


def is_starting(word: int | None) -> bool:
    """Whether the inverter is on its way up.

    Evidence that a start command was accepted, which is exactly what a wait
    needs in order to keep waiting instead of giving up or shouting.
    """
    if word is None:
        return False
    label = RUNNING_STATES.get(int(word))
    return label is not None and any(part in label.lower() for part in STARTING_WORDS)


def is_standby(word: int | None) -> bool:
    """Whether the inverter reports Standby, on either encoding.

    After a start command this is progress, not a lost command: gerd's SH8.0RT
    on P022, started once at night, went Key stop -> Standby within 3 s, sat in
    Standby for 279 s, then Starting, and Running at 369 s -- the same time as a
    run that re-sent the start four times (wiki: register-13000). A lost start
    leaves the stop word standing instead.
    """
    if word is None:
        return False
    label = RUNNING_STATES.get(int(word))
    return label is not None and label.lower() == "standby"


def low_soc_standby(
    word: int | None,
    soc: float | None,
    minimum: float | None,
    pv: float | None,
) -> bool:
    """Whether the inverter sleeps in the standby register 13017 is for.

    Standby with the battery within `SOC_MARGIN` of its minimum and less than
    `MIN_PV_W` of PV: the state the forced startup check needs and every other
    check refuses. Preflight's own guards decide the same, with a sentence
    for each refusal; this is the yes-or-no auto repeat asks before a start.
    """
    if not is_standby(word) or soc is None or minimum is None:
        return False
    if float(soc) > float(minimum) + SOC_MARGIN:
        return False
    return pv is None or float(pv) < MIN_PV_W


def is_running(word: int | None) -> bool:
    """Whether this running-state word means the inverter is working.

    Strict on purpose: an unknown code is not running, because a procedure that
    writes to an inverter should not proceed on a state nobody has a name for.
    """
    if word is None:
        return False
    label = RUNNING_STATES.get(int(word))
    if label is None:
        return False
    return any(part in label.lower() for part in RUNNING_WORDS)


# -- verdicts ----------------------------------------------------------------
#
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
NO_WINDOW = "no probe value can show a decade error here"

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
#: (`ledger.MAX_ATTEMPTS`). A cable's refusal is the device's answer.
DONGLE_REFUSAL = (
    "refused through a link not known to be the inverter's own port, where a "
    "busy WiNet-S refuses writes it would take, so the refusal says nothing "
    "about the register"
)

#: Why a 13074 readback that came back a decade off settles nothing when the
#: export limit's write scale was not determined: the run wrote its own guess,
#: the word divided by ten, so a 1:1 firmware -- or a WiNet-S echoing the word
#: it forwarded -- reads back exactly that guess. The probe declines where the
#: house's own limit leaves it no word to ask with (0 W at BiergitKraft's SH10T,
#: 2026-11-21), and no moment of the day changes the house's setting.
#: `readback` records it so, and `ledger.fold` reads kept runs the same way.
UNDETERMINED_SCALE = (
    "the export limit's write scale was not determined, so the run wrote its "
    "own guess, a tenth of the watts, and a readback a decade off is that guess "
    "coming back; a house holding a limit the scale probe can ask with can "
    f"tell, {UNCURABLE}"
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


class Probe(NamedTuple):
    """One control, and everything needed to test it without trusting it.

    `spec_units_per_count` is the load-bearing field and the only one that is
    not derived: it is typed by hand from V1.1.11, cited in the comment beside
    each row, and compared against the register map by a test rather than read
    from it. If it were taken from `field.scale` this whole module would be
    checking that a number equals itself.

    The bounds mirror `scripts/generate/tables/writes.py` exactly, which a test asserts.
    That duplication is deliberate: the library cannot import a file from
    `scripts/`, and a table two copies of which are kept equal by a test beats a
    module that only works inside a checkout.
    """

    field: str
    component: str
    spec_register: int
    spec_units_per_count: float
    unit: str
    minimum: float = 0.0
    maximum: float = 0.0
    step: float = 1.0
    minimum_field: str | None = None
    maximum_field: str | None = None
    maximum_from_battery: bool = False
    exact: tuple[int, ...] = ()
    """Legal words for an enumeration. Non-empty means there is no scale
    question here at all: the check is word equality, and a value outside this
    tuple is never written."""
    requires: Capability | None = None
    preferred: float | None = None
    """A probe value chosen by hand where the arithmetic would pick a worse
    one. Still validated against the admissibility rules, never trusted."""
    raw_only: bool = False
    """Written as a raw word to its register, never through the field. For
    registers the library maps read only -- outside Sungrow's document, so
    the integration offers no control for them -- which the run may still
    write with leave, and must always be able to put back."""
    leave: str | None = None
    """The `Options` flag a run needs before this register is snapshotted at
    all. A register nothing will write is not worth a read, and a snapshot
    of it is a restore of something never changed."""


#: The controls this procedure writes, safest first, in the order it writes
#: them. The order matters twice over: the readback phase walks it forwards, and
#: the restore walks it backwards.
PROBES: tuple[Probe, ...] = (
    # Spec reg 13059, U16, 0.0~50.0, **0.1 %** per count.
    #
    # Probe 3 %: raw 30, so a decade error either way lands inside 0..50 and is
    # therefore *measurable* rather than refused. It is also far below any
    # plausible state of charge, which is what keeps it from commanding a grid
    # charge -- see `_guard_soc`.
    Probe(
        field="battery_min_soc",
        component="fast_holding",
        spec_register=13059,
        spec_units_per_count=0.1,
        unit="%",
        minimum=0,
        maximum=50,
        step=1,
        requires=Capability.BATTERY,
        preferred=3,
    ),
    # Spec reg 13058, U16, 50.0~100.0, **0.1 %** per count.
    #
    # No decade window exists: 10x50 is above 100 and 100/10 is below 50, so a
    # scale error here can only ever surface as an exception. Reported as
    # `NO_WINDOW` rather than quietly passing, because "matched" on this row
    # means less than it does on the others.
    Probe(
        field="battery_max_soc",
        component="fast_holding",
        spec_register=13058,
        spec_units_per_count=0.1,
        unit="%",
        minimum=50,
        maximum=100,
        step=1,
        requires=Capability.BATTERY,
        preferred=95,
    ),
    # Spec reg 13100, U16, 0~100, **1 % per count** -- whole percent, sitting
    # between two 0.1 % gauges. This is the trap the module exists for, and it
    # is the one register whose effect can never be observed at all: it governs
    # what the battery keeps back for a grid outage. Leg B is the only evidence
    # obtainable about it, ever.
    Probe(
        field="battery_reserved_soc_for_backup",
        component="fast_holding",
        spec_register=13100,
        spec_units_per_count=1,
        unit="%",
        minimum=0,
        maximum=100,
        step=1,
        requires=Capability.BATTERY,
        preferred=7,
    ),
    # Spec reg 33047, U16, **0.01 kW = 10 W per count**. The YAML's NOTE above
    # "Battery max charge power" says "scale=100" and its code says
    # `scale: 10`; the code is right and the parenthetical is an arithmetic
    # slip. Confirmed on hardware, which read `[20, 10]` as 200 W and 100 W.
    Probe(
        field="battery_max_charge_power",
        component="fast_holding",
        spec_register=33047,
        spec_units_per_count=10,
        unit="W",
        minimum=10,
        maximum_from_battery=True,
        step=100,
        requires=Capability.BATTERY,
    ),
    # Spec reg 33048, U16, 0.01 kW per count.
    Probe(
        field="battery_max_discharge_power",
        component="fast_holding",
        spec_register=33048,
        spec_units_per_count=10,
        unit="W",
        minimum=10,
        maximum_from_battery=True,
        step=100,
        requires=Capability.BATTERY,
    ),
    # Spec reg 13074, U16, **1 W per count**, bounds read from registers 5622
    # and 5623 because the inverter states them and a table would not.
    #
    # This stays 1 even though most firmware writes the register in tens of
    # watts, and the distinction is the whole point of leg B.
    # `spec_units_per_count` describes what the register **contains**, which
    # is watts: 10000 back against a 10000 W maximum. The decade lives on the
    # write side alone, where a multiplying firmware scales the word before
    # storing it; the run writes at the factor `export_scale` measured, so a
    # right 900 W write leaves the raw word at 900 and this row reads
    # `matched`, and a wrong one leaves 9000 or 90 and reads `SCALED`. Setting
    # this to 10 to "agree with the write scale" would make the run green
    # against a library that had gone wrong -- the exact tautology the column
    # exists to avoid.
    Probe(
        field="export_power_limit",
        component="fast_holding",
        spec_register=13074,
        spec_units_per_count=1,
        unit="W",
        minimum_field="export_power_limit_min",
        maximum_field="export_power_limit_max",
        step=100,
        preferred=600,
    ),
    # Spec reg 13052, U16, **1 W per count**, "0-100% of BDC rated power".
    #
    # The same quantity as 33047/33048 and a decade away from them in units.
    # The note above this field in `scripts/generate/tables/writes.py` names
    # that as exactly what a hand-typed table gets wrong, which is why it gets
    # both a two-point slope and a behavioural check.
    Probe(
        field="battery_forced_charge_discharge_power",
        component="fast_holding",
        spec_register=13052,
        spec_units_per_count=1,
        unit="W",
        maximum_from_battery=True,
        step=100,
        requires=Capability.BATTERY,
    ),
    # Spec reg 33149 and 33150, 10 W per count, **undocumented in V1.1.11**.
    # The scale is the YAML's, field-proven over years rather than specified,
    # and the reference SH10RT reads 200 W and 100 W. Probed low so that a
    # threshold left high by a failed restore cannot stop a charge starting.
    Probe(
        field="battery_charging_start_power",
        component="fast_holding",
        spec_register=33149,
        spec_units_per_count=10,
        unit="W",
        minimum=0,
        maximum=1000,
        step=10,
        requires=Capability.BATTERY_START_POWER,
        preferred=60,
    ),
    Probe(
        field="battery_discharging_start_power",
        component="fast_holding",
        spec_register=33150,
        spec_units_per_count=10,
        unit="W",
        minimum=0,
        maximum=1000,
        step=10,
        requires=Capability.BATTERY_START_POWER,
        preferred=80,
    ),
)

#: The two enumerations the effect phase drives. Not in `PROBES`, because they
#: are not scale questions and must never be written by the readback walk: one
#: of them makes the inverter *do* something, and it is written only inside the
#: forced charge check, only after the power beside it has been verified.
EMS_MODE = Probe(
    field="ems_mode_selection_raw",
    component="fast_holding",
    spec_register=13050,
    spec_units_per_count=1,
    unit="",
    exact=(0, 2, 3, 4),
)
FORCED_CMD = Probe(
    field="battery_forced_charge_discharge_cmd_raw",
    component="fast_holding",
    spec_register=13051,
    spec_units_per_count=1,
    unit="",
    exact=(0xAA, 0xBB, 0xCC),
    requires=Capability.BATTERY,
)
EXPORT_MODE = Probe(
    field="export_power_limit_mode_raw",
    component="fast_holding",
    spec_register=13087,
    spec_units_per_count=1,
    unit="",
    exact=(0x55, 0xAA),
)
#: Register 31211, outside the specification (#554, #738): `0xAA` cuts PV,
#: `0x55` lets it run. An enumeration like the three above, written only by the
#: PV cut check and judged by what PV does, never by the readback walk.
PV_CUT = Probe(
    field="pv_generation_cut_raw",
    component="pv_generation_cut",
    spec_register=31211,
    spec_units_per_count=1,
    unit="",
    exact=(0x55, 0xAA),
    requires=Capability.PV_GENERATION_CUT,
)

#: Register 13017, V1.1.7's "Forced Startup Under Low SOC Standby": `0xAA`
#: wakes an inverter waiting in standby with the battery at its minimum and no
#: PV, `0x55` sends it back, and nothing else is taken (bar12, P023). Written
#: only by the forced startup check, a mode of its own because it needs the
#: one state every other check refuses to start in.
FORCED_STARTUP = Probe(
    field="forced_startup_under_low_soc_raw",
    component="fast_holding",
    spec_register=13017,
    spec_units_per_count=1,
    unit="",
    exact=(0x55, 0xAA),
    requires=Capability.FORCED_STARTUP,
    leave="forced_startup",
)
FORCED_STARTUP_ON = 0xAA
FORCED_STARTUP_OFF = 0x55

#: How long a woken inverter may take to report Running. Most take 3.5 to
#: 5.5 min, but mkaiser's SH10RT (P020, 2026-12-18) sat in Standby for 664 s
#: with 0xAA held and ran after 749 s, so well past that: a wait that ends too
#: early reads a slow wake as `NO_EFFECT`, which is never asked again.
FORCED_STARTUP_WAKE = 1200.0
#: How long it may take to go back to standby once 0x55 is written: ~20 s.
FORCED_STARTUP_SLEEP = 120.0

#: Snapshot words a register refuses to take back, and the word that restores
#: the same behaviour. **The one exception to restoring the snapshot's own
#: word**, and kept to exactly this: every SH-RT holds 13017 at 0 from the
#: factory, the register refuses 0 with exception 0x04, and 0 behaves as off,
#: which is `0x55`. The restore writes `0x55`, checks it by raw read, and says
#: so in its row; a word not listed here is restored as found or not at all.
RESTORE_EQUIVALENT: dict[str, dict[int, int]] = {
    FORCED_STARTUP.field: {0: FORCED_STARTUP_OFF},
}

#: The forced-charging schedule's registers the charge window check writes
#: (V1.1.16 33208-33214): the enable, the days, the first window and its
#: target. Counted in ones, so no scale question; snapshotted only with leave.
CHARGE_ENABLE = Probe(
    field="forced_charging_raw",
    component="forced_charging",
    spec_register=33208,
    spec_units_per_count=1,
    unit="",
    exact=(0x55, 0xAA),
    requires=Capability.FORCED_CHARGING,
    leave="charge_window",
)
CHARGE_WINDOW: tuple[Probe, ...] = (
    CHARGE_ENABLE,
    *(
        Probe(
            field=field,
            component="forced_charging",
            spec_register=register,
            spec_units_per_count=1,
            unit=unit,
            requires=Capability.FORCED_CHARGING,
            leave="charge_window",
        )
        for field, register, unit in (
            ("forced_charging_days_raw", 33209, ""),
            ("forced_charging_start_1_hour", 33210, "h"),
            ("forced_charging_start_1_minute", 33211, "min"),
            ("forced_charging_end_1_hour", 33212, "h"),
            ("forced_charging_end_1_minute", 33213, "min"),
            ("forced_charging_target_soc_1", 33214, "%"),
        )
    ),
)

#: 33209's word for every day, the days the charge window check opens a window
#: on. Every house measured holds it already; one that does is not written it.
CHARGE_EVERY_DAY = 1

#: Both discharge schedules' windows (#785): weekday 33151-33158, weekend
#: 33180-33187, outside Sungrow's document and read only in the library, so
#: written and put back by raw word. The weekend enable (33179) is never
#: written: the check moves every window, whichever day's applies.
DISCHARGE_WINDOW: tuple[Probe, ...] = tuple(
    Probe(
        field=f"{day}_discharge_{part}_{number}_{unit}",
        component=f"discharge_{day}",
        spec_register=base + 4 * (number - 1) + offset,
        spec_units_per_count=1,
        unit="h" if unit == "hour" else "min",
        requires=Capability.DISCHARGE_SCHEDULE,
        raw_only=True,
        leave="discharge_window",
    )
    for day, base in (("weekday", 33151), ("weekend", 33180))
    for number in (1, 2)
    for offset, (part, unit) in enumerate(
        (("start", "hour"), ("start", "minute"), ("end", "hour"), ("end", "minute"))
    )
)

#: Register 32998, the site import power limit (discussion #546), outside
#: Sungrow's document: a cap on grid import, 0.01 kW per count. Written and
#: put back by raw word, and only by the import limit check, under a forced
#: charge it commands itself; the integration's number is gated per watched
#: firmware (`Capability.SITE_IMPORT_LIMIT_CONTROL`).
IMPORT_LIMIT = Probe(
    field="site_import_power_limit",
    component="site_import_limit",
    spec_register=32998,
    spec_units_per_count=0.01,
    unit="kW",
    requires=Capability.BATTERY,
    raw_only=True,
    leave="import_limit",
)

#: Register 13080, the External EMS heartbeat: the seconds left before the
#: inverter leaves External EMS for self-consumption by itself. Written only by
#: the EMS heartbeat check. **Not snapshotted and not restored**, so not among
#: `ENUMERATIONS`: outside External EMS and VPP it holds nothing and reads 0,
#: what writing that 0 does was never measured, and putting the EMS mode back
#: is what clears it.
EMS_HEARTBEAT = Probe(
    field="ems_heartbeat",
    component="fast_holding",
    spec_register=13080,
    spec_units_per_count=1,
    unit="s",
    requires=Capability.BATTERY,
)

#: The registers the write-path checks write (`writepath.py`): each written
#: only with its own word, or, for the second window, while the schedule is
#: off; never through the readback walk.
BACKUP_MODE = Probe(
    field="backup_mode_raw",
    component="fast_holding",
    spec_register=13075,
    spec_units_per_count=1,
    unit="",
    exact=(0x55, 0xAA),
)
LOAD_ENABLE = Probe(
    field="load_adjustment_mode_enable_raw",
    component="fast_holding",
    spec_register=13011,
    spec_units_per_count=1,
    unit="",
    exact=(0x55, 0xAA),
)
LOAD_MODE = Probe(
    field="load_adjustment_mode_selection_raw",
    component="fast_holding",
    spec_register=13002,
    spec_units_per_count=1,
    unit="",
    exact=(0, 1, 2, 3),
)
#: Register 33179, outside Sungrow's document (#785): whether the weekend's
#: discharge windows apply. Read only in the library, so written by raw word,
#: and like the windows beside it only with their leave.
WEEKEND_DISCHARGE = Probe(
    field="weekend_discharge_raw",
    component="discharge_weekend",
    spec_register=33179,
    spec_units_per_count=1,
    unit="",
    exact=(0x55, 0xAA),
    requires=Capability.DISCHARGE_SCHEDULE,
    raw_only=True,
    leave="discharge_window",
)
#: The second forced-charging window, with the charge window's leave: the
#: schedule is not read without it. Its check writes nothing unless the
#: enable reads off, when no window can start a charge.
WINDOW_2_ENABLE = CHARGE_ENABLE
WINDOW_OFF = 0x55
WINDOW_2: tuple[Probe, ...] = (
    Probe(
        field="forced_charging_days_raw",
        component="forced_charging",
        spec_register=33209,
        spec_units_per_count=1,
        unit="",
        exact=(0, 1),
        requires=Capability.FORCED_CHARGING,
        leave="charge_window",
    ),
    *(
        Probe(
            field=field,
            component="forced_charging",
            spec_register=register,
            spec_units_per_count=1,
            unit=unit,
            minimum=0,
            maximum=maximum,
            requires=Capability.FORCED_CHARGING,
            leave="charge_window",
        )
        for field, register, unit, maximum in (
            ("forced_charging_start_2_hour", 33215, "h", 23),
            ("forced_charging_start_2_minute", 33216, "min", 59),
            ("forced_charging_end_2_hour", 33217, "h", 23),
            ("forced_charging_end_2_minute", 33218, "min", 59),
            ("forced_charging_target_soc_2", 33219, "%", 100),
        )
    ),
)
#: The EMS mode's documented options (the integration's select).
EMS_OPTIONS: tuple[int, ...] = EMS_MODE.exact

#: Numbers whose upper bound is not probed. The backup reserve's maximum is
#: 100 %, and a reserve a step above it is safe only under a battery above
#: 100 %, which no house has; 13074's write scale differs by firmware and has
#: its own refusal probe (`export_scale`).
UNBOUNDED = frozenset({"battery_reserved_soc_for_backup", "export_power_limit"})


def bounded_probes() -> tuple[Probe, ...]:
    """Return the numbers whose upper bound the write-path checks probe."""
    return tuple(probe for probe in PROBES if probe.field not in UNBOUNDED)


def bound_check(field: str) -> str:
    """Return the name of the upper-bound check of `field`."""
    return f"upper bound of {field}"


#: Every enumeration the run snapshots, restores and never walks. The import
#: limit is not one, but it is snapshotted, restored and never walked the same
#: way.
ENUMERATIONS: tuple[Probe, ...] = (
    EMS_MODE,
    FORCED_CMD,
    EXPORT_MODE,
    PV_CUT,
    *CHARGE_WINDOW,
    *DISCHARGE_WINDOW,
    IMPORT_LIMIT,
    FORCED_STARTUP,
    BACKUP_MODE,
    LOAD_ENABLE,
    LOAD_MODE,
    WEEKEND_DISCHARGE,
    *WINDOW_2,
)

EMS_FORCED = 2
EMS_EXTERNAL = 3
#: The EMS modes another controller runs the inverter in: External EMS, VPP.
EMS_CONTROLLED = frozenset({EMS_EXTERNAL, 4})
FORCE_CHARGE = 0xAA
FORCE_DISCHARGE = 0xBB
FORCE_STOP = 0xCC
MODE_ON = 0xAA
# There is deliberately no MODE_OFF or EMS_SELF_CONSUMPTION constant. Nothing
# here restores a register to a *default*; it restores the value the snapshot
# found, which is not the same thing and is the only version that is safe. A
# named default is an invitation to write the other one.

#: Writable registers this procedure deliberately does not probe, and why.
#:
#: A test requires every name in `scripts/generate/tables/writes.py`'s writable set to
#: be either in `PROBES` or in here, so a control added to the integration cannot
#: quietly escape the procedure -- it fails the suite until somebody decides which of
#: the two it is.
NOT_PROBED: dict[str, str] = {
    # The managed wallbox's block: its own test writes it, judged by the car
    # (`sungrow_modbus.wallbox.managed_test`), from the wallbox's entry.
    "ev_charger_charging_raw": (
        "starts and stops somebody's car; written by the managed wallbox test, "
        "which judges it by what the car draws, never by this walk"
    ),
    "ev_charger_mode_raw": (
        "a mode change can end a charging session; written by the managed "
        "wallbox test, which puts the house back, never by this walk"
    ),
    "ev_charger_user_current": (
        "taken only in user-defined mode, and judged by what the car draws; "
        "written by the managed wallbox test, never by this walk"
    ),
    "ev_charger_grid_purchase_raw": (
        "decides whether a car charges from the grid; no check writes it yet, "
        "and the app's switch was watched moving it both ways"
    ),
    "backup_mode_raw": (
        "a mode flag with no scale to get wrong, and turning it on changes what "
        "happens to the house in an outage; the backup mode write path check "
        "writes it only with its own word"
    ),
    "load_adjustment_mode_enable_raw": (
        "a mode flag with no scale to get wrong, and it switches a real load; "
        "the load control write path check writes it only with its own word"
    ),
    "load_adjustment_mode_selection_raw": (
        "an enumeration with no scale to get wrong, and each option changes what "
        "the load output does; written only with its own word"
    ),
    "export_power_limit_mode_raw": (
        "written only when the run was given leave to enable export limiting, "
        "and then only to put it back"
    ),
    "ems_mode_selection_raw": (
        "written by the forced charge check and, one option at a time put back "
        "at once, by the EMS mode options check; not by the readback walk"
    ),
    "battery_forced_charge_discharge_cmd_raw": (
        "written by the forced charge check, not by the readback walk"
    ),
    "pv_generation_cut_raw": (
        "a mode flag with no scale to get wrong, written only by the PV cut "
        "check, which judges it by what PV does"
    ),
    "forced_startup_under_low_soc_raw": (
        "a switch with no scale to get wrong, written only by the forced startup "
        "check, with leave, which judges it by whether the inverter wakes"
    ),
    "ems_heartbeat": (
        "a countdown in whole seconds, so a readback never matches the word "
        "written and there is no scale to get wrong; written only by the EMS "
        "heartbeat check, with leave, which judges it by when the charge ends"
    ),
    # Register 32998: a readback cannot show its scale wrong, because a cap
    # written as 10x is still accepted up to 5000 -- only what import does can.
    "site_import_power_limit": (
        "written only by the site import limit check, with leave, by raw word, "
        "under a forced charge it commands itself and judges by grid import"
    ),
    # The forced-charging schedule (V1.1.16 33208-33219). Every register in it
    # counts in ones, hours, minutes or whole percent, so there is no scale
    # for a readback to catch; and a window written into it can start the
    # battery charging from the grid at the time it names.
    **dict.fromkeys(
        (
            "forced_charging_raw",
            "forced_charging_days_raw",
            "forced_charging_target_soc_1",
            "forced_charging_target_soc_2",
            *(
                f"forced_charging_{part}_{window}_{unit}"
                for window in (1, 2)
                for part in ("start", "end")
                for unit in ("hour", "minute")
            ),
        ),
        "part of the forced-charging schedule: counted in ones with no scale to "
        "get wrong; written only with the charge window's leave, by its check "
        "or, while the schedule is off, the window 2 encoding check, because a "
        "window written into it can charge from the grid",
    ),
    # The discharge schedule (33151-33158 weekday, 33179-33187 weekend, in no
    # Sungrow document). Hours, minutes and one mode flag: counted in ones,
    # with no scale a readback could catch. A window written into it decides
    # when the battery is allowed to discharge, so the house pays for a wrong
    # one at the next peak.
    **dict.fromkeys(
        (
            "weekend_discharge_raw",
            *(
                f"{days}_discharge_{part}_{window}_{unit}"
                for days in ("weekday", "weekend")
                for window in (1, 2)
                for part in ("start", "end")
                for unit in ("hour", "minute")
            ),
        ),
        "part of the discharge schedule: counted in ones with no scale to get "
        "wrong; written only by the discharge window check, which moves every "
        "window away from now and judges by the battery stopping, because a "
        "window written into it decides when the battery may discharge",
    ),
}


# -- picking a value that can actually show a decade error -------------------

#: Values a device might already be holding, so writing one proves nothing when
#: the device ignores the write. Avoided rather than forbidden: `_admissible`
#: rejects them, and `choose_probe` steps away rather than giving up.
ROUND_NUMBERS = frozenset({0, 5, 10, 50, 100, 500, 1000, 5000, 10000})

TWO_SIDED = "a decade error either way would be visible"
ONE_SIDED_UP = "only a ten-times-too-large value would be visible"
ONE_SIDED_DOWN = "only a ten-times-too-small value would be visible"
DECADE_OUT_OF_RANGE = "no decade error would be visible; it could only be refused"


def _admissible(
    value: float,
    lo: float,
    hi: float,
    step: float,
    factor: float,
    current: float | None,
) -> bool:
    """Whether a probe value can carry evidence.

    Six conditions, and each one exists because its absence produces a result
    that *looks* like a measurement:

    * zero is the worst probe there is, because ten times zero and a tenth of
      zero are both zero;
    * out of bounds is refused, and a refusal says nothing about scale;
    * the value the register already holds cannot distinguish a device that
      wrote it from a device that ignored the write;
    * a value off the step or off the factor comes back rounded. On a scale-10
      field `encode` rounds half to even -- 205 W lands at 200 and 215 W at 220
      -- so a probe on a half-step produces an off-by-one raw that reads
      exactly like a finding and is not one;
    * a round number is what a device is most likely to be sitting on already.
    """
    if value == 0:
        return False
    if not lo <= value <= hi:
        return False
    if current is not None and math.isclose(value, current):
        return False
    if step and not math.isclose(value % step, 0.0, abs_tol=1e-9):
        return False
    if factor and not math.isclose((value / factor) % 1.0, 0.0, abs_tol=1e-9):
        return False
    return value not in ROUND_NUMBERS


def visibility(value: float, lo: float, hi: float) -> str:
    """Say which decade errors this value would make visible.

    A decade error is worth far more as an *accepted wrong value* than as an
    exception: exception 0x04 is what the inverter also returns for a value
    that is legitimately out of range, so a refusal cannot tell the two apart.
    The window where both `10*v` and `v/10` stay inside the bounds is where the
    evidence is.
    """
    up = value * 10 <= hi
    down = value / 10 >= lo and value / 10 > 0
    if up and down:
        return TWO_SIDED
    if up:
        return ONE_SIDED_UP
    if down:
        return ONE_SIDED_DOWN
    return DECADE_OUT_OF_RANGE


def choose_probe(
    probe: Probe,
    lo: float,
    hi: float,
    current: float | None,
    taken: Iterable[float] = (),
) -> tuple[float | None, str]:
    """Return a value to write, and what it would be able to show.

    Prefers the top of the decade window, because the largest signal is the one
    least likely to be lost in a clamp or a rounding. A hand-picked `preferred`
    wins where it is admissible and unused, since a few of these registers have
    a value that is obviously better than arithmetic would find -- 3 % for a
    minimum state of charge is chosen to sit below any real battery level, not
    because it is near a window edge.

    `taken` makes every value in a run unique, which is how a wrong address
    becomes visible: reading 800 out of the export register when 600 was
    written there names the mix-up instead of reporting two unrelated failures.
    """
    seen = {float(value) for value in taken}
    step = probe.step or 1.0
    factor = probe.spec_units_per_count

    if probe.preferred is not None:
        candidate = float(probe.preferred)
        if candidate not in seen and _admissible(
            candidate, lo, hi, step, factor, current
        ):
            return candidate, visibility(candidate, lo, hi)

    # The window first, then the whole range: a value that can show a decade
    # error is worth more than one that merely fits.
    windows = ((max(lo, 10 * lo), min(hi, hi / 10)), (lo, hi))
    for low, high in windows:
        if high < low:
            continue
        top = math.floor(high / step) * step
        bottom = math.ceil(low / step) * step
        candidate = top
        while candidate >= bottom:
            if candidate not in seen and _admissible(
                candidate, lo, hi, step, factor, current
            ):
                return candidate, visibility(candidate, lo, hi)
            candidate -= step
    return None, DECADE_OUT_OF_RANGE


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


# -- what a run produces -----------------------------------------------------


class ProbeResult(NamedTuple):
    """One control, written and read back on both legs."""

    field: str
    register: int
    spec_units_per_count: float
    unit: str
    original: float | None
    written: float | None
    library_read: float | None
    raw_word: int | None
    expected_raw: int | None
    ratio: float | None
    slope: float | None
    expected_slope: float | None
    verdict: str
    visibility: str
    implicates: str | None
    detail: str | None


class EffectResult(NamedTuple):
    """One behavioural check, bracketed by two readings of the same state."""

    check: str
    observable: str
    commanded: float | None
    commanded_unit: str
    before: float | None
    during: float | None
    after: float | None
    before_mad: float | None
    during_mad: float | None
    after_mad: float | None
    drift: float | None
    delta: float | None
    ratio: float | None
    verdict: str
    detail: str | None


class RestoreResult(NamedTuple):
    """One register put back, or not."""

    field: str
    original: float | int | None
    readback: float | int | None
    restored: bool
    attempts: int
    detail: str | None


class RestartResult(NamedTuple):
    """What a stop and start cost, in seconds, on this machine.

    The recovery time after a Modbus stop is undocumented upstream, and the
    five minutes the FAQ gives is for a physical cold boot, a different thing.
    Each run adds one more model, firmware and time of day to the measurements
    the restart deadlines above are sized from.
    """

    stopped_after: float | None
    running_after: float | None
    generating_after: float | None
    stop_word_seen: int | None
    polls_refused_connection: int
    settings_survived: bool | None
    verdict: str
    detail: str | None


class Outcome(NamedTuple):
    """Everything one run established, and what it could not."""

    code: int
    probes: tuple[ProbeResult, ...]
    effects: tuple[EffectResult, ...]
    restores: tuple[RestoreResult, ...]
    restart: RestartResult | None
    conditions: dict[str, Any]
    unestablished: tuple[str, ...]

    @property
    def findings(self) -> tuple[ProbeResult | EffectResult, ...]:
        """The rows a reader must not miss, scale errors first."""
        scale = [row for row in self.probes if row.verdict in (SCALED, SLOPE_WRONG)]
        acted = [
            row for row in self.effects if row.verdict in (EFFECT_SCALED, SIGN_INVERTED)
        ]
        return (*scale, *acted)

    @property
    def not_restored(self) -> tuple[RestoreResult, ...]:
        """Anything the house is still carrying. Reported first, always."""
        return tuple(row for row in self.restores if not row.restored)


# -- the parts a driver supplies ---------------------------------------------


class Clock(Protocol):
    """Time, injectable, so a test does not wait out a ten-minute budget."""

    def monotonic(self) -> float:
        """Seconds from an arbitrary origin, monotonic."""

    async def sleep(self, seconds: float) -> None:
        """Wait, or pretend to."""


class RealClock:
    """The clock a run against hardware uses."""

    def monotonic(self) -> float:
        """Return the event loop's idea of now."""
        return time.monotonic()

    async def sleep(self, seconds: float) -> None:
        """Wait for real."""
        await asyncio.sleep(seconds)


@dataclass(frozen=True)
class Options:
    """What a run has been given leave to do.

    Every one of these defaults to the cautious answer, and each is a separate
    flag rather than a level, because they are not ordered: somebody who will
    allow a restart is not thereby somebody who will allow export limiting.
    """

    allow_dark: bool = False
    """Run with no PV. Half the procedure is meaningless; the readback half
    still means everything it ever did."""

    enable_export_limit: bool = False
    """Turn on feed-in limitation for the test, and off again afterwards.
    Off by default because this is the one setting whose failed restore leaves
    the house generating less than it could."""

    restart: bool = False
    """Stop and start the inverter, and time it."""

    cut_pv: bool = False
    """Cut PV generation through register 31211 for about a minute.

    Off by default because it is the one check that takes generation away on
    purpose -- briefly, and where the register answers at all. It is what
    `capabilities.CONFIRMED_ON_FIRMWARE` is filled from: a write judged by
    what PV does, which no readback can stand in for."""

    charge_window: bool = False
    """Write a forced-charging window around the inverter's own clock and
    watch the battery start charging, then switch it off again.

    Off by default because it is a charge the house did not ask for, and with
    no sun it comes from the grid: a minute or two of it, towards a target a
    few percent above the battery's level. The window, target, days and enable
    are put back to their snapshot words afterwards, every one checked."""

    discharge_window: bool = False
    """Move both discharge windows, weekday and weekend, away from now and
    watch the battery stop discharging, then put them back.

    Off by default because the house imports from the grid while the battery
    is held. The registers are outside Sungrow's document, so this is the
    watched write that would let the integration offer them as controls."""

    import_limit: bool = False
    """Cap grid import through register 32998 during a short forced charge,
    watch import come down to the cap, and put the limit back.

    Off by default because it is a charge the house did not ask for, from the
    grid where there is no sun: the forced charge check's power, for about two
    minutes. The register is outside Sungrow's document, so this is the
    watched write that would let the integration offer it as a control."""

    ems_heartbeat: bool = False
    """Charge the battery under External EMS with register 13080, the
    heartbeat, at 40 s, write nothing more, and watch the inverter end the
    charge by itself.

    Off by default because it is a charge the house did not ask for, from the
    grid where there is no sun: the forced charge check's power, for under a
    minute. A run with this is the watched write that would let the
    integration offer the heartbeat as a control on another firmware."""

    forced_startup: bool = False
    """Run **only** the forced startup check: write 0xAA to register 13017 and
    watch an inverter in low-SoC standby start, then write 0x55 and watch it go
    back, and restore the register.

    A mode rather than one more check, because it needs the inverter in
    standby with the battery at its minimum and no PV -- the state every other
    check refuses to start in. Off by default because it wakes the inverter,
    which then draws its own consumption from the grid until it sleeps again."""

    write_paths: bool = True
    """Run the write-path checks (`writepath.py`): each control nothing else
    writes, written back with its own word; the second charging window read
    back while the schedule is off; each EMS option once, put back at once.
    On by default: none of them changes how the house runs for longer than
    one write."""

    bounds: bool = True
    """Offer each number a step above its maximum, once, and put it back at
    once: the bound a firmware enforces. Part of the write-path checks."""

    simulated: bool = False
    """Stamp the result as evidence about nothing. A simulator stores raw words
    with no scale semantics, so legs A and B agree there by construction."""

    dry_run: bool = False
    """Resolve everything, write nothing, and report what would have happened."""

    restart_only: bool = False
    """Measure the stop and start, and nothing else.

    The readback and behavioural phases write a dozen registers between them,
    and none of that is needed to time a reboot. A house lending its inverter
    for that one measurement should not have to accept the rest as the price
    -- and fewer writes before deliberately stopping somebody's inverter is the
    safer order in any case.

    Preflight still runs, because the snapshot is what answers whether the
    settings survived the restart.
    """

    skip: frozenset[str] = frozenset()
    """Checks this run leaves out, by name: a readback field (`Probe.field`) or
    a behavioural check (`coverage.EFFECT_FIELDS`' keys).

    For a house whose earlier runs have already established them
    (`ledger.established`): a run started for the one check still missing then
    writes only what that check needs, rather than every control again. A
    skipped check produces no row and no note, so a fold keeps the earlier
    run's verdict; the names go into `conditions.skipped_established`, so the
    run's own block says what it did not look at. Preflight, the snapshot and
    the restore are never skipped, and neither is the export limit's write
    scale while anything here still writes 13074."""

    futile: frozenset[str] = frozenset()
    """Checks this run leaves out because no run here will settle them
    (`ledger.futile`): tried `ledger.MAX_ATTEMPTS` times in vain, or noted as
    something waiting cannot change. Named like `skip`, left out the same way,
    and recorded apart, in `conditions.skipped_futile`, because they are not
    established. Without it a run started for another check wrote them again:
    at Mike Grant's SH15T through a WiNet-S2 the forced-charging window was
    refused 31 times and 13052's upper bound written 24 times in three days."""

    configured_battery_w: float | None = None
    """The owner's own ceiling for battery power, in watts, or None.

    The same figure the number entities take, so that `battery.ceiling` gives
    this run and those entities one answer. Without it a run computes the
    unconstrained ceiling and may ask a pack for more than its owner has said
    it should ever be asked for -- the disagreement `battery.ceiling` exists
    to prevent, and the only thing that bounds a manufactured charge or
    discharge on a battery whose owner wants it treated gently."""

    run_budget: float = RUN_BUDGET


Progress = Callable[[float, str], None]


class Guard(Exception):
    """A refusal to run, carrying the exit code it should end in.

    Refusing is a result. Every message here is written to be the whole
    explanation, because in Home Assistant it is the only thing the person who
    pressed the button will see.
    """

    def __init__(self, message: str, code: int = 2) -> None:
        """Record the message and the code the run should end in."""
        super().__init__(message)
        self.code = code


# -- the before-state, persisted before anything is written ------------------


@dataclass
class Snapshot:
    """What every control held before the run touched it.

    Persisted, flushed and its location announced **before the first write**.
    That ordering is the whole value of it: a snapshot written afterwards
    describes a house that has already been changed, and a snapshot held only
    in memory dies with the process that was going to use it.

    A field whose original value could not be read is dropped from the plan
    rather than carried. Never write what you cannot put back.
    """

    taken_at: float
    values: dict[str, float | int] = dataclass_field(default_factory=dict)
    raw: dict[str, int] = dataclass_field(default_factory=dict)
    bounds: dict[str, list[float]] = dataclass_field(default_factory=dict)
    unreadable: dict[str, str] = dataclass_field(default_factory=dict)
    battery_ceiling: float | None = None
    """What the pack takes, in W: the bound of a charge and of 13052."""
    battery_discharge_ceiling: float | None = None
    """What the pack gives, in W. Apart from the charge, which the cold cuts."""
    stopped_at: float | None = None
    """Set the moment before 0xCE goes out and cleared only once the inverter
    has been *seen* running again. A snapshot that still carries it is the one
    thing a recovery path must lead with."""
    touched: list[str] | None = None
    """Every field this run has sent a write to, refused writes included,
    recorded and flushed **before** the write goes out. Through a WiNet-S the
    snapshot is the dongle's cache and can be hours old, so a restore there
    writes back only what this run touched: writing a cached word into a
    register the run never changed could only do harm. `None` is a snapshot
    saved before this was kept, and then every field is put back."""
    moved: list[str] | None = None
    """Every touched field this run sent a word other than the snapshot's own,
    refused writes included, recorded and flushed **before** the write, as
    `touched` is. A touched field missing here was only ever sent its own word,
    which cannot have changed it whether the write landed or not, so a restore
    through a WiNet-S has nothing to put back there and leaves it alone (Omar,
    2026-11-29: 33209 refused the run's own word and then five restores of it,
    an exit 5 for a register the run could not have moved). A write whose word
    is not known beforehand counts as moved, and so does every write to 13074,
    whose firmware may multiply even its own word. `None` is a snapshot saved
    before this was kept, and then every touched field counts as moved."""

    def narrowed(self) -> Snapshot:
        """Return a copy holding only what this run may still have changed.

        The leftover a repair lists and puts back. A field never sent another
        word than its own cannot have been moved by this run, so a repair has
        nothing to do there, and listing it hides the few that matter among
        seventy. A snapshot saved before `moved` was kept is returned whole.
        """
        copy = Snapshot.from_dict(self.to_dict())
        if self.moved is not None:
            copy.without([name for name in self.values if name not in self.moved])
        return copy

    def without(self, names: Iterable[str]) -> None:
        """Drop `names` from every part: put back, or the owner's value now."""
        for name in list(names):
            self.values.pop(name, None)
            self.raw.pop(name, None)
            self.bounds.pop(name, None)
            self.unreadable.pop(name, None)
            for kept in (self.touched, self.moved):
                if kept is not None and name in kept:
                    kept.remove(name)

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-safe copy, for a file or Home Assistant's store."""
        return {
            "taken_at": self.taken_at,
            "values": dict(self.values),
            "raw": dict(self.raw),
            "bounds": {name: list(pair) for name, pair in self.bounds.items()},
            "unreadable": dict(self.unreadable),
            "battery_ceiling": self.battery_ceiling,
            "battery_discharge_ceiling": self.battery_discharge_ceiling,
            "stopped_at": self.stopped_at,
            "touched": None if self.touched is None else list(self.touched),
            "moved": None if self.moved is None else list(self.moved),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Snapshot:
        """Rebuild a snapshot saved by `to_dict`."""
        return cls(
            taken_at=float(data.get("taken_at", 0.0)),
            values=dict(data.get("values", {})),
            raw=dict(data.get("raw", {})),
            bounds={
                name: list(pair) for name, pair in dict(data.get("bounds", {})).items()
            },
            unreadable=dict(data.get("unreadable", {})),
            battery_ceiling=data.get("battery_ceiling"),
            battery_discharge_ceiling=data.get("battery_discharge_ceiling"),
            stopped_at=data.get("stopped_at"),
            touched=None if data.get("touched") is None else list(data["touched"]),
            moved=None if data.get("moved") is None else list(data["moved"]),
        )


#: What the restore walks, and in this order. Reverse of the order things are
#: written, with one rule that outranks the reversal: the forced-charge command
#: goes back to Stop **first**, before anything else, because it is the only
#: register in the set that makes the inverter do something rather than merely
#: describe a limit. Putting a power back while the inverter is still forcing a
#: charge at the old one is a worse intermediate state than any other. PV cut
#: comes straight after: it acts too, but by stopping, which costs only energy.
#: The forced-charging enable goes back with them, before its window, so a
#: half-restored schedule is one that is off.
RESTORE_FIRST = (FORCED_CMD.field, EMS_MODE.field, PV_CUT.field, CHARGE_ENABLE.field)
#: What goes back after the export power limit (13074): feed-in limitation
#: (13087), because on B001 firmware 13074 ignores every write while 13087 is
#: off -- no exception, no change. A run that lifted the mode to probe the limit
#: has to put the limit back while the mode is still on, or the limit's restore
#: lands nowhere and the house keeps the probe's value. Placed after every other
#: field `restore_order` orders; the state-of-charge pair the restore appends
#: after it touches neither register.
RESTORE_AFTER_EXPORT_LIMIT = (EXPORT_MODE.field,)


def inverter_clock(words: Sequence[int]) -> datetime | None:
    """Decode holding 5000-5005, the inverter's own clock, or None.

    Year, month, day, hour, minute, second, local time. A window is judged by
    this clock, not by the machine running the test, so a window placed by the
    wrong one could miss now entirely. A word that makes no date is None.
    """
    if len(words) < 6:
        return None
    year, month, day, hour, minute, second = (int(word) for word in words[:6])
    try:
        return datetime(year, month, day, hour, minute, second)  # noqa: DTZ001
    except ValueError:
        return None


def window_around(
    now: datetime, before: int, after: int
) -> tuple[int, int, int, int] | None:
    """Return a window from `before` minutes before now to `after` after it.

    As (start hour, start minute, end hour, end minute), or None where it
    would cross midnight: a schedule window is one day's, and which way a
    wrapping one is read is not known.
    """
    minute = now.hour * 60 + now.minute
    start, end = minute - before, minute + after
    if start < 0 or end >= 24 * 60:
        return None
    return (*divmod(start, 60), *divmod(end, 60))


def window_away(now: datetime) -> tuple[int, int, int, int]:
    """Return a one-hour window that cannot contain now, far from it.

    Late in the evening for a morning run and early in the morning for an
    afternoon one, so a window that is still in place when somebody looks is
    plainly not the owner's.
    """
    return (22, 0, 23, 0) if now.hour < 12 else (1, 0, 2, 0)


def restore_order(fields: Iterable[str]) -> tuple[str, ...]:
    """Return the fields to restore, `RESTORE_FIRST` first.

    `RESTORE_AFTER_EXPORT_LIMIT` goes after every other field here, which puts
    it after the export power limit.

    The state-of-charge pair is not ordered here: which half moves first
    depends on the values, so the restore puts it after these in the order
    `soc_pair_order` computes.
    """
    remaining = list(fields)
    first = [name for name in RESTORE_FIRST if name in remaining]
    last = [name for name in RESTORE_AFTER_EXPORT_LIMIT if name in remaining]
    middle = [name for name in remaining if name not in first and name not in last]
    return (*first, *middle, *last)


def soc_pair_order(
    current_min: float | None,
    current_max: float | None,
    target_min: float | None,
    target_max: float | None,
) -> tuple[str, ...]:
    """Return the two state-of-charge fields in an order that never crosses.

    Moving the minimum up past a maximum that has not moved yet is refused, and
    so is moving the maximum down past a minimum that has not moved yet. Raising
    the ceiling first, or lowering the floor first, is always safe.
    """
    low, high = "battery_min_soc", "battery_max_soc"
    if None in (current_min, current_max, target_min, target_max):
        return (low, high)
    if target_min > current_min:  # type: ignore[operator]
        return (high, low)
    return (low, high)


#: Components the observables live in, refreshed together so a sample is one
#: moment rather than three.
SAMPLE_COMPONENTS = ("realtime_input", "fast_input", "battery_power")
STATE_COMPONENTS = ("medium_input", "slowest_input", "fast_holding")

#: How far a probe value must stay below the state of charge before it is safe.
#: A minimum raised above where the battery actually sits is an instruction to
#: charge, and on a hybrid permitted to charge from the grid that is an
#: instruction to buy electricity.
SOC_MARGIN = 5.0

#: Above this the pack is tapering on its own and a charge check measures the
#: taper rather than the setting; below `SOC_MARGIN` above the floor there is
#: nothing to discharge.
SOC_CHARGE_CEILING = 90.0

#: The lowest state of charge at which a check asks the pack to discharge,
#: whatever `battery_min_soc` says.
#:
#: A pack keeps a floor of its own under the owner's. A Pylontech Force H1
#: behind an SH10RT with 13059 at 0 % sat at 0 W under a 2 kW load at 8.0 %,
#: 8.8 % and 10.0 %, and a forced discharge there read "nothing measurable
#: happened": the pack's floor, not the command, which held 1250 W at 59 %.
#: The ledger waits for more than this before starting a run for the check
#: (`ledger._CHARGE`), so a run it starts does not refuse at once.
DISCHARGE_SOC_FLOOR = 15.0


def discharge_floor(
    minimum: float | None, reserve: float | None, backup_mode: float | None
) -> float:
    """Return the state of charge the owner's settings stop a discharge at, in %.

    The higher of the minimum (13059) and, with backup mode (13075) on, the
    backup reserve (13100). Measured: at the reserve five forced discharges at
    two houses read 0 W, and the same inverters gave 1250 W above it
    (`.wiki/wiki/entities/register-13100.md`). With backup mode off the reserve
    binds nothing, and a mode that did not read is not taken as on.
    """
    floor = float(minimum or 0.0)
    if backup_mode == MODE_ON and reserve is not None:
        floor = max(floor, float(reserve))
    return floor


#: How far below the current state of charge the ceiling check puts `max_soc`.
#:
#: Small on purpose. The register is a *charge* ceiling, so the inverter stops
#: charging rather than discharging to meet it -- but two percent is a cheap
#: way of not depending on that, and it is still far outside the resolution of
#: the reading.
SOC_CEILING_MARGIN = 2.0

#: The lowest state of charge the ceiling check will run at.
#:
#: `battery_max_soc` cannot go below 50 %, so there has to be room for
#: `soc - SOC_CEILING_MARGIN` above that floor. This is that, plus enough that
#: a reading drifting mid-check cannot push the target under the bound.
SOC_CEILING_FLOOR = 55.0

#: What counts as "stopped" for a check whose expected outcome is that
#: something ceases. Absolute watts rather than a fraction: the quantity is
#: heading for zero, and a percentage of zero is not a tolerance.
STOPPED_W = 200.0

#: What both neighbours of a stop must clear for the stop to stand on its own.
#:
#: A stop is judged by its bracket, not by drift: a window at zero between two
#: windows of real power is the setting's doing however far the sky moved the
#: two apart. A cloud dims PV; it does not take 2 kW to 0 W ±0 and give it back
#: on cue. At gerd's SH8.0RT-V112 (B001.V000.P022, 2026-10-30) two cuts read
#: 2066 -> 0 -> 2516 W and 3063 -> 0 -> 2201 W, and the drift gate called both
#: inconclusive. The same 500 W as `PV_CUT_MIN_W`, for the same reason.
STOP_BRACKET_W = 500.0

#: What the behavioural checks command, in watts, for the forced charge, the
#: forced discharge and the export cap alike.
#:
#: **Chosen, not derived.** A figure derived from each house's own hardware
#: walks up to the pack's ceiling once earlier probes have spent the decade
#: window's values -- a 5800 W forced charge against a 5883 W pack. A number
#: that has to be read against three other functions to know what it will be
#: is a number nobody checks; this one is legible from here.
#:
#: 1250 W is large enough to clear `EFFECT_FLOOR_W` several times over, so a
#: window can tell it from the house breathing, and small enough to be
#: unremarkable on any inverter this integration supports -- about a tenth of a
#: 10 kW machine and a fifth of a 5 kW one. It is clamped to the register's own
#: bounds before use, so a pack that cannot take it gets what it can take.
FORCED_EFFECT_W = 1250.0

#: How far below the battery's *stated* ceiling a manufactured discharge aims.
#:
#: The ceiling is read once, at preflight, and it is not a constant of the
#: hardware: a BMS throttles as the pack fills and as it warms, and the same
#: house read 10000 W in the afternoon and 3200 W at 99.8 % that night. A
#: setpoint written against a ceiling read minutes earlier is therefore clamped
#: to whatever the limit has become: measured at bar12, 3158 W asked and
#: 3150 W accepted, which without headroom and `CLAMP_TOLERANCE` abandons the
#: whole export check over 8 W.
FORCE_EXPORT_HEADROOM = 0.05

#: The largest shortfall that counts as a clamp rather than a finding.
#:
#: A clamp is the device saying "not that much"; a decade error is the device
#: saying something entirely different, and it is short by about 90 %. Ten per
#: cent separates them with room to spare, and the decade verdicts are checked
#: first regardless, so this can never swallow one.
CLAMP_TOLERANCE = 0.1

#: The least export a limit check can be run against.
#:
#: The cap has to be *under* the export by more than the floor, or curtailing to
#: it changes nothing measurable. A quarter more for headroom, because the house
#: moves while the windows are taken.
MIN_EXPORT_W = 1.25 * (FORCED_EFFECT_W + EFFECT_FLOOR_W)

#: How far above the house's load a manufactured export aims, in `MIN_EXPORT_W`.
FORCE_EXPORT_MARGIN = 1.5


def export_cap() -> float:
    """Return the cap to ask for, which is simply `FORCED_EFFECT_W`.

    Not a fraction of the current export. The write scale of 13074 is measured
    per device by `export_scale` and written at that factor, so the cap on the
    wire is the cap in reality, and a fraction small enough to stay binding
    under a decade error would curtail every honest house that much harder on
    every run.

    What leg C can still show: a write that lands a decade *small* -- 125 W
    where 1250 was asked -- binds harder and reads `EFFECT_SCALED`. A write
    that lands a decade *large* binds on nothing and reads `NO_EFFECT`,
    indistinguishable from an ignored write; leg B sees that from the raw word,
    and `tests/test_write_safety.py` fails on the library's half of it at
    commit time.
    """
    return FORCED_EFFECT_W


MIN_PV_W = 200.0
"""Below this there is nothing to limit and nothing to divert, so the effect
phase is measuring noise. The readback phase does not care and still runs."""

#: What the PV cut check needs to start from, and what it writes.
#:
#: Higher than `MIN_PV_W` because the answer is a stop: from 500 W a fall to
#: under `STOPPED_W` is two and a half times the steadiest window allowed, so
#: a cloud cannot fake it.
PV_CUT_MIN_W = 500.0
PV_CUT_ON = 0xAA


class Sample(NamedTuple):
    """One moment of the house, read from three components at once."""

    at: float
    pv: float | None
    battery: float | None
    export: float | None
    load: float | None
    soc: float | None


#: The start/stop register, wearing a `Probe` so the same write helper covers it.
#: Not in `PROBES`, and outside the polled tiers: it is hand-written in
#: `components.InverterControl` because nothing reads it, and it is the one
#: register in the map that turns the inverter off.
START_WORD_PROBE = Probe(
    field="start_stop",
    component="control",
    spec_register=13000,
    spec_units_per_count=1,
    unit="",
    exact=(STOP_WORD, START_WORD),
)
