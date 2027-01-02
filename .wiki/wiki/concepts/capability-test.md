---
type: concept
title: The capability test
tags: [capability-test, writes, scale, diagnosis]
created: '2026-10-29'
---

# The capability test

Part B of a diagnosis. Part A answers "what is here" entirely by reading. Part B
**writes** each control, reads the register back against the
specification's scale, watches what the inverter does, and puts everything
back.

## Why reading is not enough

`NumberField.encode` and `decode` share one `scale`, so a wrong scale in
`registers.py` is **invisible to a readback through the library**: write
700 W, get 700 W back, every test green. The registers also mix units on
adjacent addresses: 13052 is 1 W per count, and 33047 next door is 0.01 kW.
That is where such an error would come from, and
[register 13074](../entities/register-13074.md) is where one was found.

## Three legs

| Leg | Mechanism | Catches |
| --- | --- | --- |
| **A, plumbing** | library write, library read | the write landed at the right address |
| **B, scale** | raw word vs `spec_units_per_count`, typed by hand from V1.1.11 and **never read from `field.scale`** | a wrong scale in `registers.py` |
| **C, behaviour** | what the inverter physically does | a *firmware* whose idea of the scale differs |

A column derived from the thing under test proves nothing, which is why leg
B's scale is hand-typed. `tests/test_capability_test.py` makes the two meet, so a
decade error fails the suite on the commit that introduces it.

**Leg C belongs to the test only while its write stands.** An owner's automation or an energy manager may write
the same control during the watch; then what the device does is theirs. The documented-device engine (SG,
iHomeManager, logger) reads the written controls back after the watch and calls a run whose value moved
inconclusive (`src/sungrow_modbus/capability_test/documented.py`), after one at bleughb's SG5.0RS was judged to have
had no effect ([the recording](../sources/bleughb-sg-limit-recording-2026-12-26-summary.md)).

**Through a [WiNet-S](../entities/device-winet-s.md), only leg C survives**:
the dongle forwards the write and reads it back stale. A run through a
dongle says so above its readback table, and writes a control only where its reads agreed, or where
it read 0 alone and its block and neighbours agreed on another word ([the restore](capability-test-restore.md)).
**Nor does a refusal settle
anything there**: a busy WiNet-S answers 0x04 to writes it would take
([busy WiNet-S](../queries/does-a-busy-winet-s-refuse-with-0x04.md)), so a write refused through a link not
known to be a cable is *could not tell* in the readback, the write paths, the upper bounds and the EMS
options, as in the behavioural checks, and a refused stop still gets its start
(`DONGLE_REFUSAL` in `src/sungrow_modbus/capability_test/verdicts.py`; revisions raised, so every
house measures them again).

**13074's leg B needs its write scale.** Where the scale probe cannot answer
(the house holds a limit that leaves it no word to ask with, such as 0 W),
the run writes at the factor measured on its exact firmware, and on a firmware
nobody measured it does not write 13074 at all
([register 13074](../entities/register-13074.md), `SCALE_UNKNOWN` in
`src/sungrow_modbus/capability_test/verdicts.py`). A kept run from before
wrote a tenth of the watts as a guess, and its readback a decade off is
that guess coming back: *could not tell* (`UNDETERMINED_SCALE`), not a finding. The fold
reads such runs so, and a run's outcome 4 stands only while one of
its findings, measured with current logic, still does
(`src/sungrow_modbus/capability_test/ledger.py`); at
[BiergitKraft](../entities/installation-biergitkraft.md)'s SH10T that turns 4
into 3 ([the diagnosis](../sources/sh10t-b001v001p038-3p-biergitkraft-anon-384313-battery-sbh100-winet-lan-2-summary.md)).

## Rules the procedure turns on

- **The restore comes first in every sense.** See
  [the restore](capability-test-restore.md).
- **Probe values must be able to show a decade error.** Both `10*v` and
  `v/10` have to stay inside the accepted range. Otherwise the error can only
  surface as exception 0x04, which is also what a legitimately out-of-range
  value returns, so it is not evidence. `battery_max_soc` has no such window
  at all (50..100), and the report says so rather than claiming a pass.
- **What the behavioural checks command is a stated constant**,
  `FORCED_EFFECT_W` (1250 W), clamped to the register's live bounds. It is
  never derived from other probes, which could walk it up to the pack's
  ceiling.
- **The house's own battery limits bind before a forced command.** Where
  `battery_max_charge_power` or `battery_max_discharge_power` (33047/33048)
  holds less than the command, the forced check and the manufactured export
  are commanded under it; below `EFFECT_FLOOR_W` the check is skipped with
  the limit named (`CapabilityTest._under_cap`). At
  [peter-sm](../entities/installation-peter-sm.md)'s second reading both were
  10 W, and the run reported "nothing measurable happened" for an inverter
  obeying its owner; with 10000 W in the third, all three checks acted. A 0 is not a limit: a dongle answers 0 for what it does not forward.
- **A pack's ceiling moves, so a clamp is normal near a full battery.** A
  manufactured discharge aims `FORCE_EXPORT_HEADROOM` below the ceiling and
  accepts a clamp within `CLAMP_TOLERANCE`. Decade verdicts are classified
  **first** and excluded, so the tolerance can never absorb the error the
  procedure exists to find.
- **A clamp seen by two points needs a cable.** Both points answering one word is the device holding a
  maximum only where the readback is the register; through a WiNet-S the second answer can be the first one out
  of its cache, so the run keeps what the first point showed (`tests/test_capability_test_judging.py`).
- **Leg B on 13074 needs the mode lifted**: see
  [register 13074](../entities/register-13074.md).
- **The button and the diagnosis always run `allow_dark`; the capability test on
  its own does not.** Somebody on Home Assistant OS has no terminal, and
  somebody who agreed at the end of a diagnosis has given the leave once. The
  readback half finds a factor-10 error whether or not the sun is up; the
  behavioural half skips itself and says why.
- **Under fluctuating PV the answer is a bracket, not a model.** When the
  before and after readings disagree, the run reports `INCONCLUSIVE`, never a
  failure. It uses medians, not means: a cloud edge is a step, and an MPPT
  search is a spike.
- **A check that saw nothing reports nothing.** A write whose answer was lost,
  a busy answer (0x06), or a wait whose every read was lost is `INCONCLUSIVE`
  (or the link dropped), never `NO_EFFECT`, which the ledger keeps as settled:
  the forced startup check, the documented-device engine's start/stop and the
  write paths alike ([a failed read is not a refusal](failed-read-is-not-refusal.md)).
- **A read that was lost is no sample.** A component that does not answer
  keeps the values of the poll before, so a sample gives none of its fields
  (`base._now`), a window under `WINDOW_MIN_SAMPLES` real samples did not
  read, and a decision made on one sample asks three times
  (`base._one_sample`). Counted, the old values made a "during" window that
  repeated "before" (`NO_EFFECT`, established, never asked again), kept an EMS
  heartbeat charge "held", stored a snapshot value older than its word, and
  passed the running guard on the state of a poll ago. A forced startup is
  "still in standby" only where the state was read in the wait's last
  `FORCED_STARTUP_LAST_READ` seconds, and a global MPP scan "not seen" only
  with `SCAN_SWEEP_MIN_SAMPLES` readings inside `SCAN_SWEEP_S` of the write.
  Found by reading the code, not on hardware; held by
  `tests/test_capability_test_lost_reads.py`.
- **A stop is judged by its bracket, ahead of drift.** A check whose outcome
  is that something ceases (the PV cut, the charge ceiling) is `CONFIRMED`
  when the window during is under 200 W and both neighbours are at least
  500 W (`STOP_BRACKET_W`), however far apart those neighbours are. At
  [gerd](../entities/installation-gerd.md) the drift gate called two cuts to
  0 W inconclusive (2066 -> 0 -> 2516 W, 3063 -> 0 -> 2201 W); a cloud dims
  PV, it does not take it to 0 W and give it back.
- **A forced power that landed on its command is judged the same way.** Within 25 % of the command and at least 300 W
  (`LANDING_CLEAR_W`) above both neighbours, it is `CONFIRMED` however far apart those are: a battery does not go back
  to where it was within `SETTLE`. An MG6RL read -537 -> 758 -> -245 W around a 1000 W discharge
  ([the run](../sources/mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-3-summary.md)), and published SH-RT, SH-RS
  and SH-T runs held 1250 W within 5 W between neighbours far apart, all "drift" before. One that stays at the command
  after it was withdrawn is still drift.
- **A stopped charge is given time to come back.** After the ceiling is put back the check waits up to
  `CEILING_RECOVERY` (120 s) before the window after: the MG6RL's charge took about a minute, by its owner's watch, and
  SH10T, SH15T and SH25T runs also read 0 W there. Nothing is changed any more while it waits. How long those houses
  need is not measured.
- **A pack keeps a floor under its owner's.** A check asks for a discharge
  only above `DISCHARGE_SOC_FLOOR` (15 %) as well as `battery_min_soc` + 5 %:
  at [mkaiser](../entities/installation-mkaiser.md), with the minimum at 0 %, a
  forced discharge at 8.8 % read "nothing measurable happened" from a pack idle
  under load, and held 1250 W at 59 %
  ([the recheck](../sources/mkaiser-t096-recheck-2026-11-26-summary.md)).
- **The backup reserve is a floor too.** With backup mode on, a forced discharge at the reserve reads
  0 W on two inverters that gave 1250 W above it ([register 13100](../entities/register-13100.md)), so a
  check asks for one only 5 % above the higher of the minimum and the reserve (`discharge_floor`,
  `src/sungrow_modbus/capability_test/choosing.py`), and auto repeat waits for that too (`Live.floor`).
- **The charge-ceiling check is the only safe behavioural test of a
  state-of-charge limit.** Lowering `max_soc` under a charging battery
  **stops** a charge. Raising `min_soc` above the battery would buy
  electricity, which the guards refuse. A `CONFIRMED` shows that the register
  is an enforced ceiling, not that its scale is right.
- **A simulator cannot produce a finding.** It stores raw words with no
  scale, so legs A and B agree by construction and leg C has no signal. Hence
  `--simulated`, which skips the behavioural phase and stamps the report. The integration has nobody to tell it,
  so it stamps a run itself where the device answers the simulator's placeholder serial, on any host
  (`src/sungrow_modbus/simulated.py`, `on_a_simulator` in
  `custom_components/sungrow_modbus/diagnosis_settings.py`): the inverter's, the SG's, the iHomeManager's and the
  wallbox's runs alike. A stamped run is kept apart from a device's in each ledger (`fold_key`) and unlocks nothing.
  Not by a loopback host: a real inverter behind a Modbus proxy on the Home Assistant machine is reached on 127.0.0.1
  ([Stefan's two SH6.0RT](../entities/installation-stefan.md), #845). The
  simulator answers no serial but a placeholder (`scripts/dev/simulator.py`); another simulator with a real-looking
  serial is not seen, and computes no power flows for a check to judge (`tests/test_simulated.py`).
- **A step without leave is said, not left as *readable***. A run records the
  permissions it lacked in its conditions (`not_allowed`, `src/sungrow_modbus/capability_test/engine.py`),
  and the feature report puts a set whose only check is such a step at *switched off*
  (`ALLOWED_BY` in `src/sungrow_modbus/features.py`; `tests/test_features.py`,
  `tests/test_capability_test_ha.py`). Before, an extended run with the clock's step off by default
  reported the clock as *readable*, the words of a step with nothing to write. The dashboard's tests
  card and the finished notice name the switches that are off
  (`switched_off` in `custom_components/sungrow_modbus/diagnosis_settings.py`); the clock and the wallbox's
  writes are labelled *experimental* there, each watched on one device.
- **A run holds this entry's own polling off the inverter**, through
  `SungrowRuntimeData.async_paused()` and the `polling_paused` flag that each
  coordinator reads at the *poll*. Clearing `update_interval` does not cancel
  a timer that is already scheduled. A paused coordinator returns what it
  last had, so entities hold their values.

## Stop and start

A Modbus stop is nearly instant, and the recovery is not. It takes about
2 s to stop. The return to `0x0040 Running` takes 3 to 4 minutes in daylight
and over six at night, once 530 s in the dark on an empty pack ([peter-sm](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-24-summary.md)), then up to 20 s more to generate. Much of the wait is
`0x0020 Starting` ([register 13000](../entities/register-13000.md)). The
deadline is fifteen minutes, with five each for the stop and for generation. The
terminal prints a dot every `WAIT_TICK` (10 s) while it waits.

**A forced charge or discharge that did nothing counts only on an inverter still running.** The state is read before the run and again at the end
of that check's window; without a running state the verdict is `INCONCLUSIVE`. Before, a run
begun minutes after a firmware update recorded "nothing measurable happened" for a forced charge, and found the inverter in Starting at its end
([peter-sm](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-26-summary.md)). That verdict counted as an answer, never asked again.

**Only an inverter that still runs is stopped.** At
[peter-sm](../entities/installation-peter-sm.md), a restart after dark with the pack at 1.0 %, under
its 5 % minimum, read `0x0008 Standby` 2 ms after the stop went out, where every other restart read
a stop word after 2 s: the inverter had gone to standby by itself during the run, and it stayed
there past the deadline. The run reported outcome 5 and "the link dropped", though no poll was
refused and every setting read back; the inverter ran again in the days after
([twenty-third reading](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-21-summary.md)).
So the running state is read just before the stop, and an inverter that is not running, or whose
state does not read, gets no restart (`capability_test/restore.py`, `_restart`).

**A nearly empty pack after dark is no reason to leave it out**: with the inverter still running,
it came back at 0.0 % in 271 s
([the twelfth reading](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-10-summary.md))
and at 1.4 % in 363 s
([the nineteenth](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-17-summary.md)),
both with no PV. Not every inverter does: Rittek's SH8.0RT-V112 on 95.03, at its 20 % floor with backup
mode on and no PV, reported Standby for the whole 900 s after the start
([its reading](../sources/sh80rt-v112-3p-rittek-anon-763725-battery-sbr096-meter-direct-lan-summary.md)), so one
battery level does not predict it either way. A restart that still ends in Standby at the deadline is outcome 5 all the same,
since the run stopped an inverter that ran; its result names the state last read, and says "the
link dropped" only where none could be read.

## The inverter's clock

`--clock` sets [5000-5005](../entities/register-5000-to-5005.md) 60 s ahead in one write, reads the clock twice 12 s apart and
expects both to be 60 s ahead of where it was: a stored word that does not run is no pass. The clock goes back at once, by
its offset ([the restore](capability-test-restore.md)). Never in the hour either side of the inverter's midnight, off by default in
Home Assistant (`src/sungrow_modbus/capability_test/effects_clock.py`), where the dashboard then names no *Set clock to Home Assistant time* to unlock.
Confirmed on P020 over the cable: 59.4 s of 60 s, and back within 0.2 s ([the run](../sources/mkaiser-inverter-clock-2026-12-29-summary.md)).

## Timed windows

`--charge-window` writes a forced-charging window around the inverter's own clock (holding
5000-5005) and expects a charge; `--discharge-window` moves every discharge window away from now
and expects the discharge to stop. The ordinary restore puts every word back.

The charge window leaves the days word ([33209](../entities/register-33209.md)) alone where it
already reads 1, every day, because every SH-T and an SH-RS refuse function 0x06 there, which
stopped the check before it wrote a time. Instead it writes 33209 its own word, by 0x06 and, if
refused, by 0x10, and records the answers in `conditions.forced_charging_days_write`
(`src/sungrow_modbus/capability_test/effects_schedules.py`). A word the snapshot found cannot change the
house, and one word cannot be taken in part, as a refused block can.

**The charge window works on P020, P022, P023 and the SH-RT's version 1 51.04**: every run raised charge power while the
window was open (battery charge power before, during, after):

| Run | Before | During | After | Verdict |
| --- | --- | --- | --- | --- |
| [fwitten master, P023, cable](../sources/sh10rt-v112-b001v000p023-3p-fwitten-anon-864931-battery-sbr096-meter-direct-lan-2-summary.md) | 3258.5 W | 3599 W | 3339.5 W | did as it was told |
| [gerd, P022, WiNet-S](../sources/sh80rt-v112-b001v000p022-3p-gerd-anon-002678-battery-sbr096-wallbox-winet-wlan-2-summary.md) | 1656 W | 4400 W | 1681.5 W | did as it was told |
| [gerd, P022, cable](../sources/sh80rt-v112-b001v000p022-3p-gerd-anon-002678-battery-sbr096-meter-direct-lan-2-summary.md) | 2218 W | 4399.5 W | 1875 W | could not tell |
| [mkaiser, P020, cable](../sources/sh10rt-b001v000p020-3p-mkaiser-anon-373233-battery-thirdparty-meter-direct-lan-2-summary.md) | 772 W | 4499 W | -245.5 W | could not tell |
| [JP, SH10RT-V112 on 51.04, cable behind a proxy](../sources/sh10rt-v112-3p-jp-anon-035020-battery-sbr128-meter-winet-lan-summary.md) | -694 W | 7295 W | -2137.5 W | did as it was told |

The two "could not tell" were the rule's, not the inverter's. A [2 s trace](../sources/mkaiser-charge-window-trace-2026-11-01-summary.md) at mkaiser shows
the window starting a flat 4499 W charge within 4 s and stopping within 2 s of the enable going
back, with no rebound; the house then drifted as PV fell. So **a start is now judged by its
bracket, ahead of drift**: a window standing `WINDOW_START_W` above both neighbours is the
setting's doing, as a stop between two windows of real power is (`STOP_BRACKET_W`). And the wait
after the window is 20 s, not 60. Replayed, all four runs confirm; at mkaiser the fixed check
confirmed live.

**A rise over before confirms even a battery already charging**; only a window that raised nothing
meets the floor, a battery already at `WINDOW_START_W` or more, and is then not measured rather
than `NO_EFFECT`: at mkaiser a battery charging 2747 W from PV close to its ceiling had about
90 W left for the window to add ([fifth reading](../sources/sh10rt-b001v000p020-3p-mkaiser-anon-373233-battery-thirdparty-meter-direct-lan-4-summary.md)).
The floor is fixed rather than set under the battery's estimated ceiling, which can be wrong both
ways: the same house's estimate was 2835 W, and a window there charged at 4499 W. Placed too high,
it would make a battery at its real limit a `NO_EFFECT`, which a run never asks again
(`src/sungrow_modbus/capability_test/effects_bracket.py`, `_verdict`).
**The discharge window works on P020, P022, P023, P067, P038 and the SH-RT's version 1 51.04**: moving every window away from now stopped the
discharge and the restore brought it back (battery discharge power before, during, after):

| Run | Before | During | After | Verdict |
| --- | --- | --- | --- | --- |
| [gerd, P022, cable](../sources/sh80rt-v112-b001v000p022-3p-gerd-anon-002678-battery-sbr096-meter-direct-lan-3-summary.md) | 3799 W | 0 W | 3800 W | did as it was told |
| [mkaiser, P020, cable](../sources/mkaiser-discharge-window-2026-11-04-summary.md) | 722.5 W | 0 W | 719 W | did as it was told |
| [firetribe, P023, cable through a proxy](../sources/sh60rt-v112-b001v000p023-3p-firetribe-anon-563360-battery-sbr096-meter-direct-lan-2-summary.md) | 958.5 W | 0 W | 993.5 W | did as it was told |
| [Mike Grant, SH15T on P067, through a WiNet-S2](../sources/sh15t-b000v000p067-3p-mike-grant-anon-880830-battery-sbh200-winet-lan-summary.md) | 1889 W | 0 W | 1996 W | did as it was told; the restored words cannot be read back through the dongle |
| [BiergitKraft, SH10T on P038, through a WiNet-S2](../sources/sh10t-b001v001p038-3p-biergitkraft-anon-384313-battery-sbh100-winet-lan-2-summary.md) | 549.5 W | 0 W | 628 W | did as it was told; the same |
| [JP, SH10RT-V112 on 51.04, cable behind a proxy](../sources/sh10rt-v112-3p-jp-anon-035020-battery-sbr128-meter-winet-lan-summary.md) | 1754.5 W | 0 W | 1069.5 W | did as it was told |

The check needs the battery discharging at least 500 W: a first mkaiser run at 495 W skipped it,
naming the floor, and a run with the house load raised passed. The snapshot's windows were 00:00
to 24:00 at mkaiser, so the stop is the window leaving "now", not a switch.

## Import limit

`--import-limit` writes [register 32998](../entities/register-32998.md), the site import limit,
under a forced charge it commands itself. It sizes a cap halfway between the import under the
charge and the import with no charge (load less PV), and judges import against that cap,
bracketed by the same forced charge before and after. A decade off would show as the wrong
scale. With the charge stopped, it then writes 0, 5001 and 5000 once each and records which
the inverter refuses, by exception type; a lost link is recorded as not answered. Every write
is followed by the snapshot's word, and the ordinary restore puts it back again. It skips
itself when PV covers most of the charge, so it measures best after dark.

**It confirms the cap on P020**: at mkaiser, over the cable, a cap of 1580 W took import from
2192 W to 1549 W and back to 2206 W, and 0 and 5001 were refused with 0x04
([the run](../sources/mkaiser-import-limit-engine-2026-11-07-summary.md)), as two runs by script had found
([night](../sources/mkaiser-import-limit-2026-11-07-summary.md),
[PV](../sources/mkaiser-import-limit-pv-2026-11-07-summary.md)).

**Opening the PV isolator is not the same as night.** With 0 W of PV the SH10RT first went to
Standby with the battery idle, and the run refused to start. Minutes later it was Running on the
battery and the next run went through ([the run](../sources/mkaiser-import-limit-engine-2026-11-07-summary.md)).

## EMS heartbeat

`--ems-heartbeat` writes [register 13080](../entities/register-13080.md), the External EMS heartbeat. It commands the
forced charge under External EMS (13050 = 3), writes 40 to 13080 and then nothing more, and times when the charge
ends. Entering the mode starts the count at the inverter's own 20 s, so a charge still running 28 s after the write
was held by the word written; one over by then was not, and one still running at 65 s has no heartbeat. Battery
power judges it, because a countdown read back proves nothing. Over a cable the EMS mode has to have left External
EMS too, or the pack's own limit ended the charge. Lost reads across 28 s settle nothing.

The charge is stopped and the EMS mode put back whatever happened. **13080 is neither snapshotted nor restored**:
outside External EMS and VPP it holds nothing, and what writing its 0 does is not measured
(`EMS_HEARTBEAT` in `src/sungrow_modbus/capability_test/probes.py`). It skips itself in External EMS or VPP, where
another controller runs the inverter, and when the battery is full or charging already.

**It passed on P020 and P023**, over the cable on 2026-12-18: the charge ended by itself 40 to 42 s after the write on
both ([mkaiser](../sources/mkaiser-ems-heartbeat-check-2026-12-18-summary.md),
[bar12](../sources/bar12-ems-heartbeat-2026-12-18-summary.md)), and on P022 on 2026-12-19, 38 to 40 s
([gerd](../sources/gerd-ems-heartbeat-2026-12-19-summary.md)), as the one-off runs had found
([the countdown](../sources/mkaiser-ems-heartbeat-2026-12-08-summary.md),
[the charge](../sources/mkaiser-ems-charge-2026-12-14-summary.md)). A confirmed one in a diagnosis is the evidence
for `Capability.EMS_HEARTBEAT_CONTROL` on that firmware.

## Several runs, one document

One run answers only what its moment allowed: every behavioural check looks at
the house first and skips itself with a note. The import limit needs a charge
drawn from the grid, which PV covers at noon; the PV cut needs PV; the charge
ceiling needs a charging battery. Collected as separate notes, one situation
each, the import limit alone took five raw sources at
[mkaiser](../entities/installation-mkaiser.md).

So Home Assistant keeps every finished run per inverter firmware and folds
them into one schema-3 block (`sungrow_modbus.capability_test.ledger`;
`device-diagnosis/reference.md` has the shape). The strongest verdict per check
is shown, a decade finding outranks a later match and is listed as a
contradiction, and `still_missing` names what is still to come and why. The
device's **Diagnosis: test summary** sensor (with how long a run in flight has
taken) shows the progress; five
counters (**Diagnosis: tests passed**, *failed*, *not supported*,
*inconclusive*, *not run yet*, from `ledger.counts`) split the checks by
outcome as `n/total`; **Download diagnostics** carries every run.

A cable's runs and a dongle's are never folded: through a
[WiNet-S](../entities/device-winet-s.md) a readback is the dongle's cache. A run
whose transport could not be settled (6100 neither answered nor refused) folds
with either, so one contended read does not wipe days of kept runs: its
behavioural checks count, and its readback rows are read as a dongle's, so
nothing it read back establishes a scale (`ledger.can_fold`).

The terminal's `--merge-into` folds a run into a document's runs the same way.

The mode *Extended test (auto repeat)* does the coming back, on any entry:
*Diagnosis: mode* and *Diagnosis: start* are on every inverter's device page,
under *Diagnostic*, and `sungrow_modbus.run_capability_test` is the same run
for a script. Pressing *Diagnosis: start* in that mode is the leave: it lasts until *Diagnosis: stop*, and ends at every
restart. Every run it starts leaves out what the kept runs established, the
inverter restart included, so a restart is measured once per collection, and what no run there
will settle (`ledger.futile`): a check tried three times in vain, and one noted as waiting cannot
change it, such as an upper bound a dongle took. Before that a run started for another check wrote
them again: at [Mike Grant's](../sources/sh15t-b000v000p067-3p-mike-grant-anon-880830-battery-sbh200-winet-lan-summary.md) SH15T through a WiNet-S2 the forced-charging window was refused
in 31 runs and 13052's upper bound written in 24, in three days. They are recorded in
`conditions.skipped_futile`, apart from `skipped_established`.
The three tries are one rule for all three ledgers (`src/sungrow_modbus/attempts.py`); what counts as a try is each
ledger's own. The documented devices' ledger (SG, iHomeManager) has revisions per check as the hybrid's has
(`documented_ledger.CHECK_REVISIONS`): only the runs that judged a check as the library now does settle or dispute it,
so a `NO_EFFECT` from before a limit another writer moved was told apart no longer keeps a check open for ever. A
check two current runs disagree on counts every run that tried it, measured ones included, and is given up after
three; and the results card shows the newest verdict of a run that tried the check, so a run that left it out as
established does not turn it into "not run" (`tests/test_sg_capability_test.py`).
*Diagnosis: current step* says what it waits for. Once a minute it compares the polled readings with what each missing
check needs (`ledger.NEEDS`: the import limit needs PV under 200 W and room in
the battery, the PV cut needs PV above 700 W, the forced discharge room beside PV
under the inverter's rating for what the check would command, by the check's own
rule, `room_for_discharge` in `src/sungrow_modbus/capability_test/choosing.py`)
and starts the ordinary run when one is due: its own snapshot, its own restore, the entry's options as for the
button. The next run waits by what the last was worth: 5 minutes after one that settled a
check, 30 after one that settled none, 60 after the second such in a row; a check that became possible and
was not yet tried in vain shortens that to 5, once. Each of these was seen on hardware in one afternoon at
mkaiser's ([the spacing](../sources/mkaiser-t007-spacing-2026-11-26-summary.md)); *Diagnosis: next attempt*
names the time, the earlier one while such a check is due, and is unknown while the house decides. None while the inverter is not running, two minutes of
quiet after a run, no daily cap, and it switches itself off when nothing a
moment can answer is left (`custom_components/sungrow_modbus/continuous.py`).
A night of runs at [mkaiser](../entities/installation-mkaiser.md) showed why it
waits on the running state: ten runs started into low-SoC Standby, and each was
refused (the [fourth reading](../sources/sh10rt-b001v000p020-3p-mkaiser-anon-373233-battery-thirdparty-meter-direct-lan-3-summary.md)). A check the options
refuse is never waited for.

## Write paths and readings

Two kinds of check settle what a scale readback and a watched effect cannot
(`src/sungrow_modbus/capability_test/writepath.py`,
`src/sungrow_modbus/capability_test/plausibility.py`, over the kinds of check in
`plausibility_checks.py` and the relations in `plausibility_relations.py`;
`doc/capability_tests.md` lists them):

- **Write paths**, inside a run: backup mode, load control and the weekend
  discharge enable written with their own word; the second forced-charging
  window read back with the schedule off, over a cable; each EMS mode option
  once, put back at once; and each number offered a step above its maximum,
  so a refusal records the bound the firmware enforces. A readback lost
  after the write is inconclusive, never "not enforced" or a mismatch
  ([a failed read is not a refusal](failed-read-is-not-refusal.md)). The
  feed-in ratio written and read back unchanged is a finding only over a
  cable: through a dongle, or with the read after the write lost, it is
  *could not tell* (its revision is 2, `coverage.py`).
- **Readings checked against each other**, between runs while auto repeat is
  on: power against voltage times current, daily counters against the power
  that fills them, lifetime against daily counters, a meter's phases against
  its total. Read only, and how a *sensor's* scale is tested; a median a
  clean decade off is the finding, a ratio merely off is not. The rows count
  in the same counters, and auto repeat stays on until each has an answer.

The write paths were first run on hardware at [peter-sm](../entities/installation-peter-sm.md),
over the cable, and at [ra1k-0](../entities/installation-ra1k-0.md), through a WiNet-S. Every
write path took its own word at both. **The upper bounds are the firmware's only in part**:
on P023, 13058 and 13059 refuse a step past their maximum, while 33047, 33048, 13052, 33149
and 33150 store it ([peter-sm](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-14-summary.md)), and P022 splits the
same way ([gerd](../sources/gerd-auto-repeat-2026-11-21-summary.md)); on P071, 33048 refuses it
([ra1k-0](../sources/sh20t-b000v000p071-3p-ra1k-0-anon-941258-battery-sbh400-winet-wlan-3-summary.md)).
A value the device stores is not one it will always take back: 13052 refuses anything above the
inverter's rated power, and at gerd it held 10000 W on an 8 kW model, which no restore could return.
So a control whose own value lies outside its bounds is written back to itself before the run touches
it, and left out if refused ([the day](../sources/gerd-auto-repeat-2026-11-21-summary.md)).

**The readings checks have run at [mkaiser](../entities/installation-mkaiser.md)**, over a night
and a day of observing. The six ratio checks and the lifetime-counter check hold there
([the sixth reading](../sources/sh10rt-b001v000p020-3p-mkaiser-anon-373233-battery-thirdparty-meter-direct-lan-5-summary.md)),
and one check had **failed**: `daily counters reset at midnight`, on a clock rather than on the
inverter. A daily counter resets on the **inverter's** clock, while the observation was stamped
and judged with Home Assistant's local time (`dt_util.as_local`), so an hour of timezone
difference between the two recorded a clean reset at the inverter's 00:04 as a fall "at 23:04"
([the midnight reset](../sources/mkaiser-midnight-reset-2026-11-17-summary.md)). **It is judged on
the inverter's clock now**, from the six `system_clock_*` fields the `clock` component already
polls, and the sentence prints both readings where they differ -- two measured times rather than
an offset, which a clock read every 600 s would understate. **On the corrected check the same
house passes**, at the first midnight after the restart that loaded it
([eight in one poll](../sources/mkaiser-midnight-reset-answered-2026-11-20-summary.md)), so no
readings check is failing anywhere.

**A failed readings check keeps judging, and cannot recover.** `EventCheck.observe` appends each
*distinct* failure sentence and keeps the last five, while `verdict()` returns the failure for as
long as any is held, whatever `passes` reaches. The midnight check at mkaiser's showed what that
costs when the cause recurs: a second night added a second sentence, because each carries that
day's kWh figure, and the row took one more every night
([the second night](../sources/mkaiser-midnight-reset-night-2-2026-11-18-summary.md)). Only the
revision below cleared it, which is the point of carrying one.

**A readings check carries a revision of its own**.
`CHECK_REVISIONS` in `src/sungrow_modbus/capability_test/plausibility.py` -- not the table of the
same name in `coverage.py`, which is the write paths' and which a readings row never passes
through. `as_dict` stores a revision per check and `from_dict` drops the state of a check whose
revision has moved, **that check alone**: a corrected check forgets what it judged by the rule it
no longer runs, while its neighbours keep days of ratios and trails. Nothing has to be pressed
afterwards, because ordinary polling fills a dropped row again.

**A minor update voids every kept run; a patch does not.** The integration keeps its ledger, the readings' checks and
the interactive diagnosis's runs under its minor release (`KEPT_RELEASE`, `1.0` of `1.0.13`; a store from before the
key counts as 1.0's), so 1.0 to 1.1 starts them again, as does a new firmware (the rule is one for every device, `custom_components/sungrow_modbus/kept_firmware.py`: on an SH a change in 2582, 13250, the battery's 13280 or the module's 13265; a wallbox's 21226; an iHomeManager's 8318; an SG reports nothing known to change, see [firmware gating](firmware-gating.md); a string that is only unread drops nothing), another diagnosis schema (`diagnosis_document.SCHEMA`), a cable run beside a dongle's or the reverse, a simulated run, or runs older than 30 days
(`custom_components/sungrow_modbus/capability_test.py`). Within a minor release, a fix to a behavioural check's verdict reaches the kept runs only
through `CHECK_REVISIONS` in `coverage.py`: a raised number makes the check's
kept rows stop counting as established, so it is measured again once, while every row stays in
`runs`. That matters because `NO_EFFECT` ranks as established and is never asked again. The stop
fix of 2026-11-21, signed power where `abs` took a charging battery for a discharge ignored
([gerd's auto repeat](../sources/gerd-auto-repeat-2026-11-21-summary.md)), raised the charge
ceiling, the discharge windows away from now and the discharging start threshold to 2 in 0.1.0a48;
the PV cut shares the branch but PV power is never negative. The forced charge and discharge are at 2
since 2026-11-29: a battery already charging at or above the command, and holding there, is now not
measured rather than `NO_EFFECT`. At firetribe it charged 5244 W before a 1250 W forced charge and
5303 W during, which revision 1 recorded as established
([the run](../sources/sh60rt-v112-b001v000p023-3p-firetribe-anon-563360-battery-sbr096-meter-direct-lan-2-summary.md)).
A later run there, from -209.5 W, landed on 1248 W: the inverter obeys, and that is the kept verdict
([third reading](../sources/sh60rt-v112-b001v000p023-3p-firetribe-anon-563360-battery-sbr096-meter-direct-lan-3-summary.md)). Landing on the command from elsewhere still confirms, and a clear move to a decade is still the decade finding;
a battery already within the tolerance of the command that stays there is not measured (forced charge 7, discharge 8):
an MG6RL charging 537 W from PV held 537 W under a 700 W forced charge, which landing had taken for obedience
(`src/sungrow_modbus/capability_test/effects_bracket.py`, `tests/test_capability_test_judging.py`).
The landing rule took the charge to 8 and the discharge to 9, the wait for the charge took the ceiling to 5.
The decade window around a command is its own 25 % (`DECADE_TOLERANCE`), no longer 35 %, and the caps share it: both
export limits went to 5 and the site import limit to 4, so a cap kept as a decade off at 7 % or 13 % of itself is
measured again, and a site import limit control its own run unlocked stays read-only until a run at 4 confirms it
(`src/sungrow_modbus/capability_test/unlock.py`).
The forced discharge went to 3 on 2026-12-10, for the backup reserve above. On 2026-12-21 the charge went to 3 and the discharge to 4, then to 4
and 5 for the running state. Since 3 and 4
the window opens once the battery is at the command, or after `FORCED_START_WAIT` (60 s), and `NO_EFFECT` is said only when 13050 and 13051
are read back holding the command, which its detail quotes; a read-back that fails is *could not tell* (`effects_bracket.py`). Every check a bracket judges (the charge ceiling, the PV cut, both export limits, the windows, the start thresholds, the site import limit) reads the running state at the end of its window and says `NO_EFFECT` only of an inverter that was running; each went up one revision for it. The site import limit also first looks whether its own forced charge took, at half the accepted power or more, and is not run where it did not (`effects_grid.py`, `tests/test_capability_test_import_limit.py`, `tests/test_capability_test_windows.py`). At 5 and 6
a decade or a sign finding needs the battery to have moved by more than the house moves by itself: one that stayed where it was, a tenth of
the command or its size the other way, is "nothing moved", which is asked again. An SH25T stood at 0 W for the whole window, and nothing would have asked it again
([the run](../sources/sh25t-b000v000p071-3p-oliver-graf-anon-112917-battery-sbh400-meter-direct-lan-2-summary.md)). While no run has the
current revision, only the newest older one speaks, so a raise does not bring back a verdict an
earlier raise had retired (`fold`, `ledger.py`).

The heavier instruments are still there and still mean what they meant: *Diagnosis: tests, clear
history* (`async_clear_ledger` removes the plausibility store with the ledger), and raising
`plausibility.SCHEMA`, which drops every check's evidence at every house.

**A check can measure while it judges.** A judgement that passes may leave a *note*, kept beside
the failures and reported behind the verdict whichever way the verdict goes
(`EventCheck.notes`, `_detail`, `src/sungrow_modbus/capability_test/plausibility_checks.py`). The
midnight check uses it: its sentence names **every** daily counter that fell in that one poll,
with before and after, and every counter still standing. It arrives whichever way the verdict
goes, which is what it is for -- and at a house whose clocks differ it also names both
clocks, in a pass.

What it measures is not this integration's arithmetic but the **device's**: whether an inverter
zeroes its eight daily counters in one step or across several polls. It decides a user-visible
question, because `daily_consumed_energy` adds five of them together, and a poll that caught some
reset and some not read a day's energy as a deep negative on the YAML package
([#708](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/708),
[#797](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/797)). The
integration holds that sum at zero, so the answer no longer changes what a user sees -- it says
whether the device has the behaviour at all. **Measured, and atomic on the one device that has
answered**: at mkaiser's, eight daily counters fell to zero in the same one-minute poll with none
left standing, on a day that had put 12 kWh through the meter and so had eight counters to lose
([eight in one poll](../sources/mkaiser-midnight-reset-answered-2026-11-20-summary.md)). The
clamp stays: it is the floor under that sum at every house, including the ones nobody has
observed.

**A tracker check has now answered on a second house, and answered wrong.** At
[Maximo101](../entities/installation-maximo101.md)'s SH10RS both `mppt3 carries a string` and
`mppt4 carries a string` returned *matched* after three daylight polls, and `mppt4` is a floating
input: 39.5 V to 53.6 V with **0.0 A**, while the three live trackers account for
`total_dc_power` to within 1 %
([that reading](../sources/sh10rs-b000v002p067-1p-maximo101-anon-096514-battery-sungrow-direct-lan-2-summary.md)).
`TrackerCheck` took any voltage above `TRACKER_LIVE_V`, 50 V, as a string, and an unloaded
tracker on this model drifts past that. The current is the discriminator and it answers on the
same block -- a reading of 0.0 A, not an absent register, so
[zero means absent](zero-means-absent.md) does not shield it.

**Settled in the code**: the check asks for a current of at least
`TRACKER_LIVE_A`, one count of a 0.1 A register, beside the voltage. A voltage with less says
there is nothing on the input, after `minimum` daylight polls of it; one poll carrying current
says *matched* whatever came before, so a shaded string is not written off. Where a model reports
no tracker current at all the voltage rule stands and the sentence says so, because a verdict
change for one house must not unanswer every other. Both tracker checks carry revision 2, so what
the old rule gathered is dropped at every house on update.

## Drivers

The engine is the package `src/sungrow_modbus/capability_test/`, one module per
phase (`preflight`, `readback`, `effects`, `restore`) put together in
`engine.py`, so both drivers share it:

- `device-diagnosis/scripts/python/sungrow_capability_test.py`, through the
  diagnosis;
- **Diagnosis: start** on the device page, in an extended mode, and
  the `run_capability_test` action.

Both publish into one diagnosis document (the `capability_test` block; up to
schema 24 `control_test`), and the document's `features` section says per
feature set how far the run tested it. `doc/capability_tests.md` lists, per
capability, what each mode can establish and what is still untested.

The **forced startup** check is a mode of its own (`--forced-startup`, or the
action's `forced_startup: true`), because it needs the inverter in low-SoC
standby, the state every other check refuses: see
[register 13017](../entities/register-13017.md). **Auto repeat runs it by
itself**: every other run waits for the inverter to run, but in low-SoC standby
a slot runs this mode alone, until a kept run has established it. No option
guards it -- a few minutes awake at night with the register put back to off --
and a house whose battery never empties keeps auto repeat waiting for it.
Every diagnosis with such a block is tagged `capability-test` in the
index (`.wiki/wiki/index.md`).
