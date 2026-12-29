---
type: source
title: sh5k-30-1p-scotchlinehome-anon-360583-battery-unknown-direct-lan-2.json
source_path: ../device-diagnosis/results/inverter/sh5k-30-1p-scotchlinehome-anon-360583-battery-unknown-direct-lan-2.json
ingested: '2026-12-29'
created: '2026-12-29'
tags:
  - diagnosis
  - sh5k-30
  - sh-k
  - scotchlinehome
  - direct-lan
  - capability-test
---

# SH5K-30, ScotchlineHome, over the inverter's LAN port: the same five blocks silent, and the first writes to a K

Read 2026-12-29 at 05:51 UTC (schema 34) from Home Assistant, with an extended test at 06:00 UTC and 2681 recorded
polls. Posted to #786. The owner says the other integration that polled this inverter was switched off for it; the document's
`other_pollers` field still names it. The document's stand-ins were shortened on ingest. Source:
`device-diagnosis/results/inverter/sh5k-30-1p-scotchlinehome-anon-360583-battery-unknown-direct-lan-2.json`. The machine, the battery and the second PV inverter are those of
[the first reading](sh5k-30-1p-scotchlinehome-anon-360583-battery-unknown-direct-lan-summary.md).

## The silence is the inverter's

| Block | First reading, a second client polling | This one |
| --- | --- | --- |
| 5720 for 27, 13200, 13250, 13265, 13280 | timed out 3 of 3 | timed out 3 of 3 |
| 13010 for 26 | answered in some rounds | answered in every round |

Nothing was intermittent and the link never dropped. The dump again has 5720 to 5728 as 0xFFFF and nothing from 5729 to
5746. So the five blocks are absent on `LCD_SH5K-30_V01_V01_U` (`ABSENT_ON_FIRMWARE`,
`src/sungrow_modbus/hybrid_inverter/capabilities.py`), and 5720 to 5746 is a component of its own,
`backup_and_meter_phases`, which leaves the trackers, the phase and the battery voltage readable beside it (`tests/test_k_family.py`).

## What was written

The integration granted no battery here, so every check of the battery was skipped. The rest, outcome 3, everything restored:

- **EMS modes 2, 3 and 4 taken** at 13050. The document's `features` therefore call forced charge and discharge
  confirmed; no forced charge or discharge was run on this machine.
- 13075 (backup mode), 13011 and 13002 (load control) took their own word.
- **A restart**: stopped after 2 s, running after 182 s, 25 polls refused in between; the settings survived.

## The battery

- 13023 reads 100 %, the probe of 13020 54.5 V, the maximum and minimum SoC 89 and 20 %, the backup reserve 20 %.
- **Something had commanded it before**: 13051 holds 0xBB (discharge) and the heartbeat 60 with EMS mode at 0, and 5 of
  the 2681 polls show running state 0x0800, forced mode. By whom is not known.
- By the owner, battery settings made in iSolarCloud do not last and those made at the inverter's display do. The aim is
  charging and discharging by price.

## The counters

Daily against total matched, and the daily counters reset at midnight, twice.
