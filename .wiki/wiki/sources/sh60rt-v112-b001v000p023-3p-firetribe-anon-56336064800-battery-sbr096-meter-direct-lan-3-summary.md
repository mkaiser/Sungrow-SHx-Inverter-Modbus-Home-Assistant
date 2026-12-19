---
type: source
title: sh60rt-v112-b001v000p023-3p-firetribe-anon-56336064800-battery-sbr096-meter-direct-lan-3.json
source_path: ../device-diagnosis/results/inverter/sh60rt-v112-b001v000p023-3p-firetribe-anon-56336064800-battery-sbr096-meter-direct-lan-3.json
ingested: '2026-11-29'
created: '2026-11-29'
tags:
  - diagnosis
  - sh6.0rt-v112
  - sapphire-h-b001-v000-p023
  - firetribe
  - direct_lan
  - proxy
  - capability-test
  - plausibility
---

# SH6.0RT-V112, B001.V000.P023, firetribe, through a Modbus proxy, third cable reading

Read 2026-11-28 at 12:06 UTC from Home Assistant (schema 29), posted to issue #786 on 2026-11-29. It carries eight
capability test runs from 2026-11-25 to 2026-11-28 and three days of plausibility observations. Source:
`device-diagnosis/results/inverter/sh60rt-v112-b001v000p023-3p-firetribe-anon-56336064800-battery-sbr096-meter-direct-lan-3.json`.
The [second reading](sh60rt-v112-b001v000p023-3p-firetribe-anon-56336064800-battery-sbr096-meter-direct-lan-2-summary.md)
held the first of these runs.

| | |
| --- | --- |
| Installation | [firetribe](../entities/installation-firetribe.md) |
| Model | [SH6.0RT-V112](../entities/device-sh-rt.md), 6000 W rated |
| Stand-in serial | `anon-56336064800` |
| Inverter firmware | [`SAPPHIRE-H_B001.V000.P023`](../entities/firmware-sapphire-h-b001-v000-p023.md) |
| Battery | [SBR096](../entities/device-sbr-battery.md) |
| Transport (owner) | the inverter's own LAN port, through a Modbus proxy |
| Other pollers (owner) | a second Home Assistant with the YAML package, and the wallbox |
| At the time | SoC 8.0 %, battery power -222 W (charging 222 W), running |

Every component answered; all 39 blocks answered in the block read test, none intermittent and no reconnects.

## Capability test: eight runs

| Run (UTC) | Outcome | PV | SoC |
| --- | --- | --- | --- |
| 2026-11-25 10:31 | 3 | 1106 W | 8.8 % |
| 2026-11-25 12:24 | 3 | 2139 W | 10.0 % |
| 2026-11-25 13:52 | 3 | 1119 W | 10.5 % |
| 2026-11-25 15:08 | 3 | 163 W | 11.6 % |
| 2026-11-25 15:15 | 3 | 0 W | 10.7 % |
| 2026-11-26 10:13 | 0 | 91 W | 62.3 % |
| 2026-11-26 13:06 | 3 | 216 W | 11.7 % |
| 2026-11-28 12:07 | 0 | 1976 W | 8.0 % |

The battery ceiling was 4860 W in every run. Nothing was left unrestored; 362 registers were already original at
restore.

- **Forced charge** (run of 2026-11-25 15:08): charge power -209.5 W before, **1248 W during** a 1250 W command,
  -212 W after. This is the verdict the second reading could not give (the battery was already charging at 5244 W
  there): the inverter obeys [13052](../entities/register-13052.md) on P023.
- **Forced discharge** (2026-11-26 13:06): discharge power 281.5 W before, **1251 W during** 1250 W, 210.5 W after.
- **Export power limit** (2026-11-26 10:13): a 1250 W limit took export from 2328.5 W to **1134.5 W**, then back to
  1983 W, export made by discharging 4620 W. The first watched effect of [13074](../entities/register-13074.md) at
  this house, ten watts per count as its readback said.
- **Charge ceiling** (2026-11-26 10:13): charging 3802 W, 0 W under a ceiling of 60.3 %, 3801 W after.
- **Backup reserve** read back as written (2026-11-26 10:13). **13059** refuses 51 % with 0x04, above its 50 %
  maximum.
- **Upper bounds of 33047, 33048, 13052** (4960 W over a 4860 W maximum) and 33149, 33150 (1010 W over 1000 W):
  stored, not enforced, as at gerd and peter-sm.

## Plausibility: three days, all matched but one

4414 observations from 2026-11-25 10:55 to 2026-11-28 13:06. Power balance (median ratio 0.941), battery, tracker
and phase voltage times current, the meter's phases and its export, every daily counter against its power and every
lifetime counter against its daily one matched; lifetime counters never fell (4410 events), daily counters reset at
00:02 three times and kept up (507 moves); running states 0x0040 4313, 0x0800 19, 0x8000 82.

**Battery level follows its power: off.** Twice, 1.0 kWh went into the battery while the level fell, from 11 to 5 %
and from 5 to 0 %. The sign is not the cause: the forced charge above reads +1248 W as charging, the convention the
check integrates by (`src/sungrow_modbus/capability_test/plausibility_relations.py`, `SocDirection`). Open:
[does the battery level fall while charging near empty?](../queries/does-the-battery-level-fall-while-charging-near-empty.md)
