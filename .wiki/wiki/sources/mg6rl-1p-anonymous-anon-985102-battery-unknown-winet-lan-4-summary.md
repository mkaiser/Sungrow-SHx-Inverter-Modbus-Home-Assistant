---
type: source
title: mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-4.json
source_path: ../device-diagnosis/results/inverter/mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-4.json
ingested: '2027-01-01'
created: '2027-01-01'
tags:
  - diagnosis
  - mg6rl
  - mg
  - barite-h-b001-v001-p021
  - winet-s2
  - read-only
  - cluster
---

# MG6RL on BARITE-H P021, anonymous, the cluster master: single reads against the blocks

Home Assistant's diagnosis on 1.2.0b1, read 2027-01-01 at 02:51 UTC (schema 36), read only, at night. Posted to #786 together
with [the slave's](mg6rl-1p-anonymous-anon-618028-battery-none-winet-lan-summary.md). Source: `device-diagnosis/results/inverter/mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-4.json`. The machine, its battery and
its [WiNet-S2](../entities/device-winet-s.md) are on [the first reading](mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-summary.md).

- **It is a cluster master now**: 33500 reads 0xAA where it read 0x55 the day before, 33501 reads 160. 36 of 40 blocks
  answered, the same four refused.
- **Nine of 487 holding registers read 0 alone and a value in a block**: 31216, 31227, 33031, 33032, 33146, 33208 (85),
  33541, 33542 and 33545. Every one of them the slave's dongle shows too. Nothing was lost and the run reached them all.
  There is no cable to say which answer the inverter holds; at [gerd](../entities/installation-gerd.md) it was the block's
  ([the comparison](dongle-read-framing-2027-01-01-summary.md)).
- **33214 follows the app's battery schedule while 33208 stays off** (the owner's record in #786, local time): 80, the charging
  period's target, on 30 December at 19:12; 75 at 06:24, 70 at 07:38 and 95 at 10:00 on the 31st, with 33208 at 85 and
  the window 00:00-24:00 throughout. It reads 95 here. Two further periods, at 13:00 and 17:00, did not change it.
- **Tracker 2 had a string on it in the extended runs** of 31 December (owner): its 6 A at 297 V was real. The 18 W first
  reported was read the evening before, with nothing connected.
