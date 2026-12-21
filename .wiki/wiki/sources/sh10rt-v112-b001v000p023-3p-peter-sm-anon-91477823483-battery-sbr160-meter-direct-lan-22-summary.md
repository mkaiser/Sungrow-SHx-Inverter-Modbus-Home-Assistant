---
type: source
title: sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-22.json
source_path: ../device-diagnosis/results/inverter/sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-22.json
ingested: '2026-12-21'
created: '2026-12-21'
tags:
  - diagnosis
  - sh10rt-v112
  - sapphire-h-b001-v000-p023
  - peter-sm
  - direct_lan
  - capability-test
  - import-limit
  - recording
---

# SH10RT-V112, B001.V000.P023, peter_sm, the inverter's own LAN port, twenty-fourth reading

Read 2026-12-21 at 09:04 UTC by the integration, schema 33, posted by Korsberg to issue #786 under the first
reading's file name. Committed unchanged as `-22`. Source: `device-diagnosis/results/inverter/sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-22.json`.

| | |
| --- | --- |
| Installation | [peter-sm](../entities/installation-peter-sm.md) |
| Model | [SH10RT-V112](../entities/device-sh-rt.md), type code `0x0E0F`, three phase |
| Stand-in serial | `anon-91477823483` |
| Inverter firmware | [`SAPPHIRE-H_B001.V000.P023`](../entities/firmware-sapphire-h-b001-v000-p023.md) |
| Transport (measured) | direct to the inverter's LAN port |
| Battery | [SBR160](../entities/device-sbr-battery.md) at unit 200, five modules, firmware `SBRBCU-S_22011.01.30` |
| At the time | running state `0x8000` **Stop**, PV 0 W with 484.8 V on tracker 2, load 513 W, import 575 W, SoC 0.0 % |

## The inverter had been stopped for three hours

The document's recording holds a sample a minute. At 06:00:50 UTC (07:00 in the house) one sample changes four things at once:
running state to `0x8000`, `battery_max_discharge_power` 10 to 10000 W, the forced-charging schedule off, and its end hour
24 to 0. It stayed stopped to the last sample, 09:03:50 UTC, while tracker 2 rose to 485 V and gave no power. The
capability test did not do it: its last run that wrote was on 2026-12-20 at 04:09 UTC and came back to Running after 364 s,
and today's run was refused because of the stop. Three settings changing within the same minute, on the hour, point to an
automation or a person; which is a question for the owner.

**The battery stood at 0.0 %**, and `battery_max_charge_power` has held 10 W since 2026-12-13: neither the sun nor a schedule
can charge it past that.

## Eight runs, seven of them new

Three of the new ones were refused, in Standby (two) or Stop (one). New in the others, every restore read back:

- **The [site import limit](../entities/register-32998.md) held a third time**, on 2026-11-24: a 2340 W cap took import from
  2968.5 W to 2297 W, 2962 W after.
- **Forced charge, forced discharge and the export limit** acted in the same run: 1250 W, 1249 W, and an export of 2539.5 W held at
  1250.5 W against 1250 W. The export limit's write went through 13074 [times ten](../entities/register-13074.md), as before.
- **33213 lost the connection a fourteenth time** (word 49), and 33154 after it; 33154 lost it in the run before **without**
  33213 having been written ([the query](../queries/does-writing-33213-drop-the-link-at-peter-sm.md)).
- **EMS modes 2, 3 and 4 were all taken** on 2026-12-20; in the runs before it, 3 lost the connection twice (2026-11-24) and 4 once
  (2026-12-13).
- **Four restarts**, all without PV: Running again after 361 to 364 s, with the pack at 0.0 % and 0.1 % in two of them, so an empty
  pack does not always keep the inverter in Standby. One reports that a setting did not survive and not which; every
  restore read back, and the owner says many automations of theirs change settings.
- Upper bounds and write paths as in the twenty-third reading.

## Plausibility

Over 16067 observations from 2026-11-18: the power balance, the phases, the meter, the daily import and the lifetime counters
match. Battery voltage times current "could not tell", at a median ratio of 1.743, where the twenty-third reading had 0.984;
the document does not say why. Running states: Running 13374, Standby 2467, Stop 184, Derating Running 42.
