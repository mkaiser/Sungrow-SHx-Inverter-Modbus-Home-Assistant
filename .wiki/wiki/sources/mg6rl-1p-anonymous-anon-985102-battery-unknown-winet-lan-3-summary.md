---
type: source
title: mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-3.json
source_path: ../device-diagnosis/results/inverter/mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-3.json
ingested: '2026-12-31'
created: '2026-12-31'
tags:
  - diagnosis
  - mg6rl
  - mg
  - barite-h-b001-v001-p021
  - winet-s2
  - capability-test
  - forced-charge
---

# MG6RL on BARITE-H P021, anonymous, through a WiNet-S2: the second extended run, with a battery power set

Home Assistant's diagnosis on 1.0.12, read 2026-12-31 at 07:30 UTC (schema 35), carrying two capability-test runs:
06:57 UTC, the same checks as [the first extended run](mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-2-summary.md),
and 07:38 UTC with the battery's maximum power set to 1000 W in the options (5518 W PV, battery 81.3 %). Posted to
#786 by AndreSteynPersonal. Source:
`device-diagnosis/results/inverter/mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-3.json`. The machine
and its transport are on [the first reading](mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-summary.md).

## What the second run watched

- **Export limit at 1250 W: done as told**, export from 2703 W to 1250 W and back to 2330 W. P021 is not
  firmware-gated for it; this settles the first run's *could not tell*.
- **Forced charge at 700 W: recorded as done as told, but not measured.** The battery was charging 537 W from PV
  before, during and after. Revision 7 of the check (1.1.0) reads that as *not measured* and asks again
  (`src/sungrow_modbus/capability_test/effects_bracket.py`, [the capability test](../concepts/capability-test.md)).
- **Forced discharge at 1000 W: could not tell**, though the battery went from charging 537 W to discharging
  758 W and export rose from about 2330 W to 3370 W (#786); *after* read -245 W, still settling back, so the
  check took the input to have drifted. T-355 (Forced discharge settling).
- **Charge ceiling at 79.3 %: could not tell** again: 497 W to 0 W, and 0 W at *after*; it came back within about a
  minute (#786). T-356 (Charge ceiling recovery wait).
- **13057, 13058 and 33047's upper bounds**: 0x04 through the dongle again for 101 % and 51 %; 1100 W was taken,
  which a dongle's readback cannot confirm as stored.

## What it could not run

- **Import limit and EMS heartbeat**: PV was charging the battery and covering the forced charge, too little
  import for a cap, too much charge for a heartbeat's end to be told (the run says after dark).
- **The forced-charging schedule**: 33208 again 0 read alone, 85 with its neighbours and in a block, so it was
  never written; [the WiNet-S page](../entities/device-winet-s.md).
- **`battery_max_discharge_power`**: the house's 2700 W lies above the 1000 W entered in the options, so it was
  left out.

14 settings were written back and 70 found at their original value. One restore shows the dongle's stale
readback: 13051 written back to 187 (0xBB) read 204 (0xCC); the write was taken, and its readback is not read
through a WiNet-S.
