---
type: source
title: mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-2.json
source_path: ../device-diagnosis/results/inverter/mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-2.json
ingested: '2026-12-31'
created: '2026-12-31'
tags:
  - diagnosis
  - mg6rl
  - mg
  - barite-h-b001-v001-p021
  - winet-s2
  - capability-test
---

# MG6RL on BARITE-H P021, anonymous, through a WiNet-S2: the first extended run

Home Assistant's diagnosis on 1.0.12, read 2026-12-31 at 06:53 UTC (schema 35), with one capability-test run in
daylight (4933 W PV, battery 71.4 %), without the restart part. Posted to #786 by AndreSteynPersonal, who asked for
[the second run's document](mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-3-summary.md) to be used
instead; that one carries a run of its own beside a re-run of this one. Source:
`device-diagnosis/results/inverter/mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-2.json`. The machine
and its transport are on [the first reading](mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-summary.md).

## What the run watched

- **Global MPP scan ([30230](../entities/register-30230.md))**: tracker 2 from 297 V to 137 V after 0xAA. P021
  joins `CONFIRMED_ON_FIRMWARE[GLOBAL_MPP_SCAN_CONTROL]` (`src/sungrow_modbus/hybrid_inverter/capabilities.py`).
- **EMS modes 2, 3 and 4 taken**, 0 held; backup mode (13075), load control (13011, 13002) and the weekend
  discharge switch (33179) each took their own word.
- **[13074](../entities/register-13074.md) stores a written word as handed**: the held 6000 W written back was
  accepted, which 60000 W would not have been.
- **Export limit at 1250 W: could not tell**, though export went from 2273.5 W to 1250 W and back to 1891 W: the
  input moved across the measurement.
- **Charge ceiling: could not tell**: charging went from 514 W to 0 W at the ceiling and was still 0 W when the
  check read *after*. The owner saw it come back about a minute after the ceiling was lifted (#786);
  T-356 (Charge ceiling recovery wait).
- **13057 and 13058 refused 101 % and 51 % with 0x04** through the dongle, which says nothing about the
  registers ([busy WiNet-S](../queries/does-a-busy-winet-s-refuse-with-0x04.md)).

## What it could not run

- **Forced charge, forced discharge, import limit and EMS heartbeat**: the forced charge power could not be
  resolved, because the BMS limits and the BDC rating read 0 here. The owner then entered a battery power of
  1000 W in the options for the second run.
- **The forced-charging schedule**: 33208 read 0 alone and 85 with its neighbours and in a block, so it was never
  written (`TWO_ANSWERS`, `src/sungrow_modbus/capability_test/verdicts.py`); the dongle's framing, on
  [the WiNet-S page](../entities/device-winet-s.md).

Six settings were written back and 36 were found at their original value.
