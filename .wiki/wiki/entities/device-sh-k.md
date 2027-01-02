---
type: entity
title: SH-K hybrid inverters
tags: [inverter, sh-k, single-phase]
created: '2026-12-28'
---

# SH-K hybrid inverters

The K family (`Family.K`, `src/sungrow_modbus/hybrid_inverter/capabilities.py`): the SH5K-V13, SH3K6, SH4K6, SH5K-20,
SH3K6-30, SH4K6-30 and SH5K-30 (`DEVICE_TYPES`, `src/sungrow_modbus/const.py`). Two have been read: an SH5K-30
(type code `0x0D0C`) over its own LAN port ([ScotchlineHome](installation-scotchlinehome.md),
[the first diagnosis](../sources/sh5k-30-1p-scotchlinehome-anon-360583-battery-unknown-direct-lan-summary.md),
[the second, with an extended test](../sources/sh5k-30-1p-scotchlinehome-anon-360583-battery-unknown-direct-lan-2-summary.md)). And an SH5K-V13 (`0x0D03`, version 1 `LCD_SH5K-V13_V40`) over its own LAN port behind a Modbus proxy, without a
battery ([Wayne](installation-wayne.md), [the diagnosis](../sources/sh5k-v13-1p-wayne-anon-159613-battery-none-direct-lan-summary.md)): 5720, 13200 and 13250-13280
timed out there too, 3 of 3 rounds, so its version 1 is in `ABSENT_ON_FIRMWARE` with the same capabilities. And a
second SH5K-30 on **version 1 `LCD_SH5K-30_V01_V01_O`**, with a BYD battery over its own LAN port and no other poller
([the diagnosis](../sources/sh5k-30-1p-anonymous-anon-246263-battery-unknown-direct-lan-summary.md)): the same five
blocks timed out 3 of 3 rounds, so version O is in `ABSENT_ON_FIRMWARE` too. Read before 1.0.13b1, it shows the battery
missed exactly as on ScotchlineHome's first reading: `battery_voltage` None, no battery granted, 33047 and 33048 at
655350 W.

## What is established

On that one machine:

- **Version 1 (2582) is `LCD_SH5K-30_V01_V01_U`** and version 2 `MDSP_SH5K-30_V01_V01_R`: no `SAPPHIRE`, `PEARL` or
  `SUNSTONE` series.
- **6100 answers** on the LAN port, so the transport reads as direct ([transport detection](../concepts/transport-detection.md)).
- **5720 for 27, 13200, 13250, 13265 and 13280 time out** rather than refuse, in every round of both readings, the
  second without the other client: absent on this firmware (`ABSENT_ON_FIRMWARE`, `capabilities.py`).
- **So 5720 to 5746 is read as a component of its own**: inside the fast input component its silence emptied the
  trackers, the phase and battery voltage too, and without battery voltage no battery was granted
  (`tests/test_k_family.py`). Not yet seen working on a K.
- **An SH5K-V13 without a battery never answers the battery's settings**: 33047, 33149, 33151, 33179 and 33207 timed out
  at Wayne's, and electric-node's on the same version gave up the four components holding them after every reload on
  1.1.0 (its owner's log, #786). Whether the firmware or the missing battery is the reason is open: the SH5K-30 with a
  battery answers 33047. So the version is not gated for them; 33047-33048 and 33149-33150 are components of their own
  (`layout.py`), which leaves the EMS mode and the feed-in limit read, and without a battery nobody is asked for a
  diagnosis over them (`custom_components/sungrow_modbus/silent_blocks.py`, `tests/test_k_family.py`).
- **The battery reads through 13023 to 13025** (level, health, temperature) and the probe of 13020; 5083, 5084 and
  5639 read 0xFFFF, and so do 33047, 33048, 5628, 5635 and 5636, which decode as no value; 13087 and 31213 read 0xFFFF as a raw code.
- **13050 to 13052 answer**, and EMS modes 2, 3 and 4 were taken, as were backup mode and load control with their own
  word. A restart took 2 s to stop and 182 s to run again ([the test](../sources/sh5k-30-1p-scotchlinehome-anon-360583-battery-unknown-direct-lan-2-summary.md)). No forced charge or discharge has been run
  on a K, nor any write to a battery setting.
- The energy counters behave: daily against total matched, and the daily counters reset at midnight.
- **On 1.2.0b3 the SH5K-30 gets its battery**: battery voltage 57.5 V, both trackers and the phase read, only 5720-5746
  and the firmware blocks silent ([the third reading](../sources/sh5k-30-1p-scotchlinehome-anon-360583-battery-unknown-direct-lan-3-summary.md)).
- **5214, 5242, 5601-5608 and 5631 answer all ones**: battery power and the meter's power decode to -1 W, the grid
  frequency to 655.35 Hz, battery current to -0.1 A, while 13022 and 13001 give the battery's power and direction.
  `battery_power` read -1 in every SH5K-30 reading, at both houses. So on the K family those six fields' all ones read as
  no value (`ALL_ONES_ON_K`, `src/sungrow_modbus/hybrid_inverter/registers.py`, through `SungrowInverter.field`): the
  battery's power comes from 13022 signed by 13001, and no meter is granted. 0xFFFF at 5242 is no value on every model.
  T-388 (K family all-ones readings).
- **5639 reads 0xFFFF** on every K read, so the battery's capacity is not reported.

## Diagnoses

- [SH5K-30, ScotchlineHome, the third reading, on 1.2.0b3](../sources/sh5k-30-1p-scotchlinehome-anon-360583-battery-unknown-direct-lan-3-summary.md)
- [SH5K-30, ScotchlineHome, the second reading, with an extended test](../sources/sh5k-30-1p-scotchlinehome-anon-360583-battery-unknown-direct-lan-2-summary.md)
- [SH5K-30, ScotchlineHome, over the inverter's LAN port](../sources/sh5k-30-1p-scotchlinehome-anon-360583-battery-unknown-direct-lan-summary.md)
- [SH5K-30, anonymous, version O with a BYD battery, with an extended test](../sources/sh5k-30-1p-anonymous-anon-246263-battery-unknown-direct-lan-summary.md)
- [SH5K-V13, Wayne, over the inverter's LAN port behind a Modbus proxy](../sources/sh5k-v13-1p-wayne-anon-159613-battery-none-direct-lan-summary.md)
