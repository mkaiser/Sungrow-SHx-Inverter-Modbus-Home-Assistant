"""What a run is measured against: its budgets, waits, windows and limits in watts.

Numbers only, each with the measurement it came from.
"""

from __future__ import annotations

# -- budgets -----------------------------------------------------------------
#
# Ten minutes, spent deliberately. The phases below, `CEILING_RECOVERY` with
# them, add to 555 seconds rather than to 600, and the slack is not an
# oversight: a phase budgeted to the cap is a phase that kills the run on a
# slow link and loses the findings it already had, which is the same reasoning
# as `block_test.NARROW_BUDGET`.
#
# Every deadline is absolute and computed once at the start, never
# cumulatively, so a preflight that overruns eats its own slack and never the
# readback's.

PREFLIGHT_BUDGET = 45.0
READBACK_BUDGET = 180.0
EFFECT_BUDGET = 210.0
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

WINDOW_MIN_SAMPLES = 3
"""Samples a window needs to be a reading at all. Lost reads are not samples,
so a window read through contention may hold one or two: a median of those
is one read's word, and a "during" that thin cannot say nothing moved."""

STOP_POLL = 1.0
"""Longest a check's wait goes on after the run was asked to stop."""

SETTLE = 8.0
"""Seconds discarded after a write, before the window that measures it."""

FORCED_START_WAIT = 60.0
"""Longest wait, after `SETTLE`, for the battery to reach a forced power.

An SH25T (B000.V000.P071, 2026-12-21) discharging 120 W stood at exactly 0 W
from 8 to 28 s after a 1250 W forced charge, which read as nothing measurable;
minutes later, already charging, it obeyed one. A battery that is there
already costs one sample, so only a slow one waits."""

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

CEILING_RECOVERY = 120.0
"""Longest wait, after `SETTLE`, for a charge to come back once the ceiling is.

An MG6RL's came back about a minute after `battery_max_soc` was put back
(#786, both runs). `SETTLE` alone opened the window after on 0 W, there and on
SH10T, SH15T and SH25T houses, and a stop nobody saw end is `INCONCLUSIVE`. A
battery already charging again costs one sample. Added to the behavioural
phase, so the wait takes no later check's time."""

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
LANDING_CLEAR_W = 300.0
"""How far a forced power that landed on its command must stand above both its
neighbours to be judged by its bracket, ahead of drift.

A battery that was charging does not go back to where it was within `SETTLE`:
an MG6RL read -537 -> 758 -> -245 W around a 1000 W discharge (#786), and
SH-RT, SH-RS and SH-T houses held 1250 W within 5 W between neighbours far
apart, all called drift."""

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

#: The clock check (`Options.clock`).
CLOCK_BUDGET = 40.0
CLOCK_SHIFT_S = 60.0
"""How far the clock is moved: well past the tolerance, and short enough that
a schedule running on the inverter's clock starts or ends a minute early."""
CLOCK_WATCH_S = 12.0
"""Between the two readings after the write. Longer than twice the tolerance,
so a clock that holds the written time and does not run is told apart."""
CLOCK_TOLERANCE_S = 3.0
"""The clock shows whole seconds, and a read or a write takes up to one more
on a slow link."""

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
#: single start command as from five. **Once 530 s**, at peter-sm's
#: SH10RT-V112 in the dark on an empty pack, the slowest of 42. Fifteen minutes
#: is more than one and a half times that, because the cost of waiting too long is
#: a slow diagnostic where the cost of waiting too little is telling somebody
#: their inverter is dead while it boots.
RESTART_RUNNING_DEADLINE = 900.0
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

#: The global MPP scan check (`effects_scan.ScanSteps`).
#:
#: Judged by the trackers' voltage, not by power: a scan sweeps each
#: tracker's operating voltage across its range and back in about a second
#: and a half, at any PV power (watched at 220 W on an SH10RT, P020: MPPT1
#: from 414 V to 358 V and 518 V, MPPT2 from 471 V to 277 V). So it needs
#: only a tracker that is tracking, and reads as fast as the link answers.
SCAN_MIN_W = 100.0
"""Total DC power below which the trackers may not be tracking at all."""
SCAN_BEFORE = 2.0
"""Seconds of samples before the write, for each tracker's own wander."""
SCAN_WATCH = 10.0
"""Seconds of samples after the write. The watched scan was over by 1.6 s."""
SCAN_SAMPLE = 0.2
"""Seconds between samples: the voltages refresh about every 0.4 s."""
SCAN_SWEEP_V = 30.0
SCAN_SWEEP_RATIO = 0.10
"""A tracker's voltage leaving its own range before the write by both this
many volts and this share of its median is a sweep. The watched one left by
56 V (13 %) at the least; clouds move an operating voltage by a few volts."""
SCAN_SWEEP_S = 2.0
"""Seconds after the write in which a sweep happens, if one does: the watched
one's 1.6 s and a little. Readings after it saw the trackers back in place."""
SCAN_SWEEP_MIN_SAMPLES = 2
"""Readings inside `SCAN_SWEEP_S` it takes to say no tracker moved: with fewer
the sweep itself went unread, however many readings followed it."""
SCAN_MIN_SAMPLES = 5
"""Fewer samples than this after the write, and a sweep could have fallen
between two of them."""
