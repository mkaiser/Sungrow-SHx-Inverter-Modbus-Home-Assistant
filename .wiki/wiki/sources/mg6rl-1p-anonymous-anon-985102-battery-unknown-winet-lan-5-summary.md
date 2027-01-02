---
type: source
title: mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-5.json
source_path: ../device-diagnosis/results/inverter/mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-5.json
ingested: '2027-01-02'
created: '2027-01-02'
tags:
  - diagnosis
  - mg6rl
  - mg
  - barite-h-b001-v001-p021
  - winet-s2
  - capability-test
---

# MG6RL on BARITE-H P021, anonymous: forced charge and discharge, and a schedule that refuses its hours

Home Assistant's diagnosis on 1.2.0b3 (schema 37), read 2027-01-02 at 07:56 UTC, holding three extended runs of that
morning (07:45, 07:51 and 08:01 UTC), master/slave mode switched off for the test. Posted in #840 and #786 by its
owner. Source: `device-diagnosis/results/inverter/mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-5.json`.
The machine, its rebuilt 48 V battery without BMS communication and its [WiNet-S2](../entities/device-winet-s.md) are
on [the first reading](mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-summary.md).

## The capability test

- **Forced discharge**: 600 W commanded, 605 W measured, from charging at 583 W, and 156 W of charge after.
- **Forced charge**: 600 W commanded, 559 W measured, from discharging at 592 W.
- **The charge ceiling**: charging went from 602 W to 0 W and came back to 539 W, within the longer recovery wait.
- **The EMS heartbeat**: the charge ended by itself 42 to 44 s after 40 s was written. Now in `EMS_HEARTBEAT_CONTROL`,
  keyed by version 1 `BARITE-H_01011.01.21` (`src/sungrow_modbus/hybrid_inverter/capabilities.py`).
- **The global MPP scan** again: tracker 1 from 277 V to 72 V.
- **The forced-charging window could not be written**: 33209 (the days) refused its own word by 0x06 and by 0x10 in
  all three runs, exception 0x04.
- **The discharge windows away from now**: 33180 (`weekend_discharge_start_1_hour`) refused the write of 22 with 0x04,
  and then its restore of 0 five times, so run 3 ended in outcome 5. Through a WiNet-S a refused write is not known not
  to have landed, so the run could not say it was unchanged. By the owner, the sensor still reads 00:00-24:00 after two
  reloads, and the repair's restore was refused too; they kept the value. The weekday discharge hours took their writes.
- Both refusing registers belong to a schedule that is off: 33208 (forced charging) and 33179 (weekend discharge) read
  85. The owner's guess: the inverter takes a schedule's days and hours only while it is on. T-392 (Disabled schedule
  refuses hours).
- The upper bounds could not tell through the dongle; EMS modes 2, 3 and 4 were taken.

## By the owner

- **With master/slave mode off the other MG6RL still followed**: when this one discharged at 900 W before the runs,
  the other one's battery went to 919 W of discharge by itself, until its *Battery max discharging power* was set to
  10 W.
- It took three runs: the charge ceiling needs the battery charging from the sun, the forced charge and the heartbeat
  need it not charging.
- The daily direct consumption stood at 0 kWh while its total rose 20.5 kWh (plausibility).
