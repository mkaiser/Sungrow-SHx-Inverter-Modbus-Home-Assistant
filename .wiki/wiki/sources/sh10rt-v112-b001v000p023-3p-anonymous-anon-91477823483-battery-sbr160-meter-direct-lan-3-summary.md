---
type: source
title: sh10rt-v112-b001v000p023-3p-anonymous-anon-91477823483-battery-sbr160-meter-direct-lan-3.json
source_path: ../device-diagnosis/results/inverter/sh10rt-v112-b001v000p023-3p-anonymous-anon-91477823483-battery-sbr160-meter-direct-lan-3.json
ingested: '2026-12-24'
created: '2026-12-24'
tags:
  - diagnosis
  - sh10rt-v112
  - sapphire-h-b001-v000-p023
  - anonymous
  - direct_lan
  - capability-test
---

# SH10RT-V112, B001.V000.P023, anonymous, the inverter's own LAN port, thirty-first reading

Read 2026-12-24 at 10:44 UTC by the integration, schema 34, posted to issue #786 (comment 8030451344). Signed
`anonymous`; the stand-in makes it the inverter of the thirty before. Its capability test block holds two runs, the
[thirtieth reading](sh10rt-v112-b001v000p023-3p-anonymous-anon-91477823483-battery-sbr160-meter-direct-lan-2-summary.md)'s
of 2026-12-23 and a new one at 10:53 UTC. Source:
`device-diagnosis/results/inverter/sh10rt-v112-b001v000p023-3p-anonymous-anon-91477823483-battery-sbr160-meter-direct-lan-3.json`.

| | |
| --- | --- |
| Installation | [peter-sm](../entities/installation-peter-sm.md) |
| Model | [SH10RT-V112](../entities/device-sh-rt.md), three phase |
| Inverter firmware | [`SAPPHIRE-H_B001.V000.P023`](../entities/firmware-sapphire-h-b001-v000-p023.md), versions 1 and 2 `.95.15` |
| Battery | [SBR160](../entities/device-sbr-battery.md), firmware `SBRBCU-S_22011.01.30`, SoC 69.6 % |
| At the time | PV 355 W, load 1691 W from the battery |

## What it shows

- **The first effects watched on version 1 `.95.15`**, all as commanded (outcome 0):

| Check | Commanded | Before / during / after |
| --- | --- | --- |
| forced charge | 1250 W | -1476.5 / 1248 / -1456 W |
| forced discharge | 1250 W | 1464 / 1249 / 1473 W |
| export limit ([13074](../entities/register-13074.md)), export made by discharging 4420 W | 1250 W | 2845 / 1249.5 / 2849 W |
| discharge windows away from now | no discharge | 1464 / 0 / 1460.5 W |
| [site import limit](../entities/register-32998.md) | 2090 W | 2718 / 2077 / 2705.5 W |
| EMS heartbeat (13080) | 40 s | the charge ended between 43 and 45 s |

- **13088 followed 13074** during the export limit: 100 % before, 12.5 % at 1250 W of 10000 W. Written on 2026-12-23, 99 %
  read back as 99.0 % and moved 13074 to 9900 W.
- 13059 refuses 51 % with 0x04.
- **Every block answered** a lone client, three rounds, no reconnect, while the owner's log on 1.0.4 holds eight 10 s
  timeouts between 09:17 and 11:30 local time (`fast_input`, `realtime_input`): [contention](../concepts/contention.md), as
  the reading before showed.
- **The owner polls the slowest group every 10 s** for a fresh import counter (`contention.intervals_seconds` has no 600).
  The energy counters are now read every 60 s.
- Not checked: the charge ceiling, the export limit on PV, the PV cut (336 W of PV) and the start thresholds.
