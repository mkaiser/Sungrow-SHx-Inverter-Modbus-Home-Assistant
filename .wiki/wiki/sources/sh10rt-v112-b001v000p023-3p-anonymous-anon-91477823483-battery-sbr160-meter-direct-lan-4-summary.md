---
type: source
title: sh10rt-v112-b001v000p023-3p-anonymous-anon-91477823483-battery-sbr160-meter-direct-lan-4.json
source_path: ../device-diagnosis/results/inverter/sh10rt-v112-b001v000p023-3p-anonymous-anon-91477823483-battery-sbr160-meter-direct-lan-4.json
ingested: '2026-12-25'
created: '2026-12-25'
tags:
  - diagnosis
  - sh10rt-v112
  - sapphire-h-b001-v000-p023
  - anonymous
  - direct_lan
  - capability-test
---

# SH10RT-V112, B001.V000.P023, anonymous, the inverter's own LAN port, thirty-second reading

Read 2026-12-25 at 18:25 UTC by the integration on 1.0.7, schema 34, attached to issue #826. Signed `anonymous`; the
stand-in makes it the inverter of the thirty-one before. Its capability test block holds three runs, the two of the
[thirty-first reading](sh10rt-v112-b001v000p023-3p-anonymous-anon-91477823483-battery-sbr160-meter-direct-lan-3-summary.md)
and a new one at 18:25 UTC. Source:
`device-diagnosis/results/inverter/sh10rt-v112-b001v000p023-3p-anonymous-anon-91477823483-battery-sbr160-meter-direct-lan-4.json`.

| | |
| --- | --- |
| Installation | [peter-sm](../entities/installation-peter-sm.md) |
| Model | [SH10RT-V112](../entities/device-sh-rt.md), three phase |
| Inverter firmware | [`SAPPHIRE-H_B001.V000.P023`](../entities/firmware-sapphire-h-b001-v000-p023.md), versions 1 and 2 `.95.15` |
| Battery | [SBR160](../entities/device-sbr-battery.md), five modules, firmware `SBRBCU-S_22011.01.30`, SoC 0.5 %, SoH 96 % |
| Transport (owner and measured) | the inverter's own LAN port, a WiNet-S fitted but not in the path; no proxy, no other poller (owner) |
| At the time | Standby, PV 0 W, load 490 W from the grid; 33047 (charge limit) 10 W |

## What it shows

- **Every block answered** three rounds of three with the entry's polling held off, no reconnect, nothing narrowed.
- **The owner's log in #826 holds what the reading cannot**: every 6 to 16 minutes one read of `fast_input` (5010)
  or `realtime_input` (12999) times out after 10 s, and tmodbus logs `[Errno 104] Connection reset by peer` in the
  same second; slowing the two fastest groups to 10 s and 15 s did not stop it. The owner ticks that nothing else
  polls, the YAML package included, which contradicts the second Home Assistant this installation's page blamed.
  So the inverter resets a lone client's session under steady polling; why is open. What the integration does about
  it is T-265 (Ride out session resets).
- The plausibility checks matched over 3384 observations from 2026-12-23 on; none contradicted.
- The capability test refused to run (outcome 2): the inverter was in Standby with the battery at 0.5 %.
- The charge limit (33047) still reads 10 W, the value asked of the owner after the
  [thirtieth reading](sh10rt-v112-b001v000p023-3p-anonymous-anon-91477823483-battery-sbr160-meter-direct-lan-2-summary.md).
