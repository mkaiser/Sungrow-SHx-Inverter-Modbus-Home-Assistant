---
type: source
title: sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-25.json
source_path: ../device-diagnosis/results/inverter/sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-25.json
ingested: '2026-12-21'
created: '2026-12-21'
tags:
  - diagnosis
  - sh10rt-v112
  - sapphire-h-b001-v000-p023
  - peter-sm
  - direct_lan
  - capability-test
  - standby
---

# SH10RT-V112, B001.V000.P023, peter_sm, the inverter's own LAN port, twenty-seventh reading

Read 2026-12-21 at 17:04 UTC by the integration, schema 33, posted by Korsberg to issue #786 (comment 7920850863) as a `.json.gz`, taken after
the owner had stopped their automation. Committed unpacked and unchanged as `-25`. Source:
`device-diagnosis/results/inverter/sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-25.json`.

| | |
| --- | --- |
| Installation | [peter-sm](../entities/installation-peter-sm.md) |
| Model | [SH10RT-V112](../entities/device-sh-rt.md), type code `0x0E0F`, three phase |
| Stand-in serial | `anon-91477823483` |
| Inverter firmware | [`SAPPHIRE-H_B001.V000.P023`](../entities/firmware-sapphire-h-b001-v000-p023.md), version 1 `SAPPHIRE-H_01011.95.14`, version 2 `SAPPHIRE-H_03011.95.14` |
| Battery | [SBR160](../entities/device-sbr-battery.md) at unit 200, five modules, firmware `SBRBCU-S_22011.01.30` |
| Transport (measured) | direct to the inverter's LAN port |
| At the time | Standby, dark (0 V on both trackers), load 809 W, import 820 W, SoC 0.1 % (the pack's own: 5.1 %) |

## The test did not run

The eleventh run was refused before any write, outcome 2: the inverter reported Standby. The ten before it are those of the
[twenty-sixth reading](sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-24-summary.md).

## The recording: how it went to Standby

- 15:00 UTC: the discharge limit went from 10 W to 10000 W.
- 15:01 UTC: the charging schedule was off, its end hour 0 instead of 24, and the state Standby instead of Running, dark, at 0.1 %.
- 15:59 UTC: the charge limit went from 10 W to 10000 W, the last change of a setting in the recording.

So with an empty pack and no sun it slept as soon as the schedule ended. The document does not say who made the changes; the owner's automations
make such changes [on the hour](../entities/installation-peter-sm.md).

## The owner's account

By the owner's comment, their automation controls the charging to stay under a hard kWh limit and holds no stop. An analysis they posted found no
stop pressed or written in Home Assistant's history around the stop at 07:00 local time that day, and the state back by itself at 12:50. On dark
days tracker 1 reads 0 V, on bright ones 250 to 280 V, so [0 V there](sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-23-summary.md) was weak light.
