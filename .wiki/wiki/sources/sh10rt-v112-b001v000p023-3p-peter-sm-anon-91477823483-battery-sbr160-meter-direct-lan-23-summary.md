---
type: source
title: sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-23.json
source_path: ../device-diagnosis/results/inverter/sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-23.json
ingested: '2026-12-21'
created: '2026-12-21'
tags:
  - diagnosis
  - sh10rt-v112
  - sapphire-h-b001-v000-p023
  - peter-sm
  - direct_lan
  - capability-test
  - recording
---

# SH10RT-V112, B001.V000.P023, peter_sm, the inverter's own LAN port, twenty-fifth reading

Read 2026-12-21 at 13:48 UTC by the integration, schema 33, with a capability test that ended at 13:59 UTC, posted by Korsberg to issue #786 under
the first reading's file name. Committed unchanged as `-23`. Source: `device-diagnosis/results/inverter/sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-23.json`.

| | |
| --- | --- |
| Installation | [peter-sm](../entities/installation-peter-sm.md) |
| Model | [SH10RT-V112](../entities/device-sh-rt.md), type code `0x0E0F`, three phase |
| Stand-in serial | `anon-91477823483` |
| Inverter firmware | [`SAPPHIRE-H_B001.V000.P023`](../entities/firmware-sapphire-h-b001-v000-p023.md) |
| Transport (measured) | direct to the inverter's LAN port |
| Battery | [SBR160](../entities/device-sbr-battery.md) at unit 200, five modules, firmware `SBRBCU-S_22011.01.30` |
| At the time | Running, PV 0 W with 463.8 V on tracker 2 and 0 V on tracker 1, load 2896 W, import 2950 W, SoC 0.1 % (the pack's own: 5.1 %) |

## The owner's automations, minute by minute

The owner says that automations of theirs decide when the battery is used, and that the old YAML package runs on another Home
Assistant beside this integration. The recording, a sample a minute, holds what changed on 2026-12-21 (UTC, one hour behind the house):

| Time | Change |
| --- | --- |
| 06:00 | discharge limit 10 to 10000 W, forced-charging schedule off, its end hour 24 to 0; **state Running/Derating to Stop** in the same sample |
| 09:10 | site import limit 9.90 to 9.58 kW |
| 10:00 | the three settings of 06:00 back to 10 W, on and 24; the inverter stays in Stop |
| 11:30 | forced-charging schedule off |
| 11:35 on | `battery_max_charge_power` up by 200 W, mostly each minute, from 10 to 7010 W, back to 10 W, and again three times |
| 11:50 | **Stop to Running** by itself or by a start nobody recorded; it had been stopped for 5 h 50 min |
| 13:30 | charge limit 10 W, forced-charging schedule on |

So the settings are the owner's automations. What stopped the inverter is still not known: nothing records who wrote a stop, and the
only thing seen with it is the 06:00 change.

## The battery charged while the state read Stop

From 11:36 to 11:49 UTC the state was `0x8000` and the battery charged from the grid, right at the limit as it rose: 408 W at 410 W,
1008 W at 1010 W, 1608 W at 1610 W, 2208 W at 2210 W, 2809 W at 2810 W, with the import higher by as much. So
**[13000](../entities/register-13000.md)'s Stop does not mean the battery is idle**, and
[33047](../entities/register-33047-and-33048.md) is obeyed within the minute. Once the state left Stop, the battery stayed at 0 W
at limits up to 7010 W. What asked for the charge is not in the document: the forced command and the EMS mode did not change.

**No PV all day**: 0.0 kWh, at most 87 W for a few minutes near noon, tracker 1 at 0 V where it read 241 V on 2026-12-12.

## The ninth run

Eight runs are those of the [twenty-fourth reading](sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-22-summary.md). The new one, outcome 3:

- **No write lost the connection.** EMS modes 2, 3 and 4 were taken. 33213 was not tried, the owner's charging schedule being on.
- Seven of seven readbacks matched; 13074 [times ten](../entities/register-13074.md), as before. Write paths and unenforced upper bounds as before.
- Nothing about the battery's or the PV's behaviour could be tested: both limits held at 10 W, SoC 0.1 %, PV 0 W.
- **A restart without PV at 0.1 %**: stopped in 2.0 s, Running after 301 s, settings kept.
- **The restore wrote back a setting the run had not written**: `forced_charging_end_1_hour`. No window check ran, and the two runs before it,
  with the same EMS mode writes, found it unchanged. The run lasted from about 13:49 to 13:59 UTC (its stamp is its end); that
  one of the owner's automations wrote it meanwhile is likely, not measured.

## Plausibility

Over 16351 observations: the power balance (0.980), the phases, the meter, the daily and now the lifetime import match. Battery voltage times current
"could not tell", as before. Running states: Running 13455, Standby 2467, Stop 350, Derating Running 79.

## Evaluated against the code

- **A setting someone else changes during a run now stays as it is and is named in the report**, over a cable as through a dongle
  ([the restore](../concepts/capability-test-restore.md)). This run was made before that. The [next reading](sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-24-summary.md) has the same checks leaving the end hour alone.
- **`0x8000` stays "Stop"** in `derived.RUNNING_STATES` (`src/sungrow_modbus/hybrid_inverter/derived.py`): the word is the manufacturer's, and
  battery power is a sensor of its own.
- The first probe of MPPT1's voltage had no answer, where the reading before lost 5001 instead: single lost reads, with a second
  Modbus client on the same port ([contention](../concepts/contention.md)).
