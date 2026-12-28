---
id: T-272
title: PV power below 5017
status: Done
assignee: []
created_date: '2026-12-27T10:16:56Z'
updated_date: '2026-12-28T09:03:34Z'
field_updated_at:
  content: '2026-12-28T09:03:34.894Z'
  status: '2026-12-28T09:03:34.894Z'
labels:
  - inverter
  - agent
milestone: m-0
dependencies: []
priority: medium
ordinal: 128000
workflow_history:
  - at: '2026-12-27T10:16:56Z'
    status: Ready
  - at: '2026-12-28T09:03:34Z'
    from: Go
    status: Done
requires:
  - "go: the maintainer's go to ask a P023 owner for a dusk recording"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Fall back to the MPPT sum where register 5017 reads 0 W while the MPPTs carry power, as SH-RT firmware P023 does below about 160-257 W.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
1. Measure first: a dusk recording on a P023 inverter (fwitten's master or slave; or the capability test's plausibility recording, if their ledger holds the polls) gives the threshold and says whether 13002 (daily PV) misses the same energy.
2. Library: a derived PV power: 5017, or the MPPT V*I sum where 5017 reads 0, the sum is at least one current step (0.1 A) and the inverter is running. Behaviour, not a firmware gate: P020/P022 never take the fallback because 5017 is not 0 there.
3. Point every consumer at it: the total PV input power sensor (keeps its legacy id, unit and state_class), the flow card, site PV power, inverter self consumption (T-254 (Meterless self consumption)), continuous.py's ledger and low-SoC standby check, the capability test's preflight/base/restore PV reads. The plausibility checks keep the raw register, since they judge it.
4. Tests from the four committed P023 diagnoses; wiki page on 5017 (entities/register-5017) with the evidence; doc where the sensor is described.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-27 11:25 CET: opened from fwitten's screenshots (a production Home Assistant, kept out of the repo), which showed the same at low PV. Committed diagnoses agree: on P023, 5017 read 0 at MPPT V*I 104-160 W with AC positive and running state 0x0040 (sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-4.json and -13.json, sh10rt-b001v000p023-3p-anonymous-anon-725337-battery-unknown-meter-direct-lan.json, sh10rt-v112-b001v000p023-3p-anonymous-anon-334551-battery-sbr128-meter-direct-lan.json), and matched from 257 W up; P020 (mkaiser 173->139 W) and P022 (gerd 201->147 W) report low power. Also skews T-254 (Meterless self consumption): PV 0 makes it about -AC. Plan: where 5017 is 0 and the MPPT sum > 0, use the sum (total_dc_power consumers: flow card, site, self consumption, continuous.py); decide whether per firmware or always; wiki page on 5017.

2026-12-27 11:45 CET: wiki page entities/register-5017 written (committed diagnoses only; one P023 reading gave 105 W at an MPPT sum of 82 W, so the zero is not decided by power alone). Running: read-only dusk recording at mkaiser's SH10RT (P020, the baseline, not P023) 15:00-17:15 CET, every 5 s, script /tmp/dusk/record.py, data /tmp/dusk/dusk-2026-12-27.csv (5017, MPPT V/I, 13034, battery power, running state, SoC; 13002 each minute). Next: read it into a .wiki/raw note (P020 low-power tracking, MPPT-sum accuracy, 13002 vs 5017's integral); ask fwitten for the same on P023 (draft for the maintainer); then the two decisions in the plan's step 2-3.

2026-12-27 11:50 CET: the P023 dusk data can come from the entry's Diagnosis: recording switch (read-only, every polled reading once a minute, in Download diagnostics); the capability test cannot, its daylight starts at 1000 W. Next: draft the request to fwitten (master and slave, afternoon to dark), on the maintainer's go.

2026-12-28 09:42 CET: the request to an owner is dropped (the maintainer, 2026-12-28); measured instead read-only over fwitten's tunnel at both P023 inverters' LAN ports, 08:52 to 10:30 CET, every 5 s (.wiki/raw/witten-low-light-5017-2026-12-28.md; data /tmp/dusk/witten-{master,slave}-2026-12-28.csv). So far: 5017 reads 0 W on every poll below about 100 W of tracker sum, flickers between 0 and the real figure from 100 to about 200 W (last 0 at a sum of 197 W), holds above; where it answers it agrees with the sum within the current's step. Implemented, uncommitted, gate running: Derived.pv_power (5017, or the tracker sum where 5017 is 0, a tracker carries current and the inverter runs; is_running moved into derived.py), SungrowInverter.counted renamed shown and handing out the PV stand-in too (STOOD_IN_FOR), used by the PV sensor, the Site, total site PV, inverter self consumption, continuous.py and the capability test's guards, samples and restart wait; plausibility keeps field. Tests in tests/test_derived.py and tests/test_external_generation.py; doc/architecture.md. Next: at 10:30 the final numbers and whether 13002 misses the energy into the raw note, entities/register-5017 and the log; tunnel down; commit.

2026-12-28 10:03 CET: done. Gate exit 0, 15289 passed, 1 skipped. The recording ended at 10:02 (830 polls per inverter, none failed), recorders stopped, tunnel down. 13002 stepped twice on each inverter at 5017's integral (0.100-0.104 and 0.199-0.209 kWh), the stand-in integral 0.025-0.03 kWh ahead: the inverter's day counter leaves the low-light energy out, and stays as the inverter counts it. Not done: the string inverter's map has no stand-in (no reading shows the zero there).
<!-- SECTION:NOTES:END -->
