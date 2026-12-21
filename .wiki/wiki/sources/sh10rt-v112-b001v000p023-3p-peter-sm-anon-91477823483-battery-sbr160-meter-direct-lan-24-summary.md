---
type: source
title: sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-24.json
source_path: ../device-diagnosis/results/inverter/sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-24.json
ingested: '2026-12-21'
created: '2026-12-21'
tags:
  - diagnosis
  - sh10rt-v112
  - sapphire-h-b001-v000-p023
  - peter-sm
  - direct_lan
  - capability-test
  - restart
---

# SH10RT-V112, B001.V000.P023, peter_sm, the inverter's own LAN port, twenty-sixth reading

Read 2026-12-21 at 14:39 UTC by the integration, schema 33, with a capability test that ended at 14:53 UTC, posted by Korsberg to issue
#786 as a `.json.gz`. Committed unpacked and unchanged as `-24`. Source: `device-diagnosis/results/inverter/sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-24.json`.

| | |
| --- | --- |
| Installation | [peter-sm](../entities/installation-peter-sm.md) |
| Model | [SH10RT-V112](../entities/device-sh-rt.md), type code `0x0E0F`, three phase |
| Stand-in serial | `anon-91477823483` |
| Inverter firmware | [`SAPPHIRE-H_B001.V000.P023`](../entities/firmware-sapphire-h-b001-v000-p023.md) |
| Transport (measured) | direct to the inverter's LAN port |
| Battery | [SBR160](../entities/device-sbr-battery.md) at unit 200, five modules, firmware `SBRBCU-S_22011.01.30` |
| At the time | Running, dark (0.3 V on tracker 2), load 995 W, import 1059 W, SoC 0.1 % (the pack's own: 5.1 %) |

## The tenth run, the ninth's checks again

Nine runs are those of the [twenty-fifth reading](sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-23-summary.md); the new one, outcome 3, made the same checks 54 minutes later with the
same settings held:

- **`forced_charging_end_1_hour` held 24 throughout this time**, where the run before found it changed. So the run's own writes do not move it
  every time, which points to someone else's write in that run.
- **The longest restart measured anywhere: Running after 530 s**, in the dark at 0.1 %, stopped in 2.0 s, settings kept. The next longest of 42 is
  367 s. The run's deadline was 600 s; it is 900 s since ([the capability test](../concepts/capability-test.md)). What made it slow is not in the document.
- No write lost the connection, 33213 not tried; EMS modes 2, 3 and 4 taken, seven of seven readbacks matched, 13074
  [times ten](../entities/register-13074.md), bounds as before.
- Nothing about the battery's or the PV's behaviour could be tested, for the reasons of the run before.

## The recording

The site import limit went from 9.58 to 10.03 kW at 14:13 UTC, written by neither run. The state read Derating Running from 14:18 to 14:27 UTC
with no PV. Home Assistant's recording started anew at 14:16 UTC.

## Plausibility

Over 16390 observations, as in the twenty-fifth reading: the power balance 0.984, battery voltage times current "could not tell". Running states:
Running 13485, Standby 2467, Stop 350, Derating Running 88.
