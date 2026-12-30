---
type: source
title: sh10rt-v112-3p-anonymous-anon-927333-battery-sbr096-winet-wlan.json
source_path: ../device-diagnosis/results/inverter/sh10rt-v112-3p-anonymous-anon-927333-battery-sbr096-winet-wlan.json
ingested: '2026-12-30'
created: '2026-12-30'
tags:
  - diagnosis
  - sh10rt-v112
  - sapphire-h-01011-95-01
  - winet
  - capability-test
  - ems-heartbeat
  - import-limit
  - global-mpp-scan
---

# SH10RT-V112 on 01011.95.01, anonymous, a WiNet-S on WLAN: heartbeat, import limit and MPP scan watched

Home Assistant's diagnosis, read 2026-12-29 at 15:05 UTC (schema 35), with five capability-test runs between 13:42 and
15:06 UTC. Posted to #786 by a contributor who asked to stay anonymous. Source:
`device-diagnosis/results/inverter/sh10rt-v112-3p-anonymous-anon-927333-battery-sbr096-winet-wlan.json`.

| | |
| --- | --- |
| Model | [SH10RT-V112](../entities/device-sh-rt.md), type code `0x0E0F`, three phase |
| Stand-in serial | `anon-927333` |
| Version 1 / 2 | [`SAPPHIRE-H_01011.95.01`](../entities/firmware-sapphire-h-01011-95-01.md) / `SAPPHIRE-H_03011.95.01`; 13250, 13265 and 13280 are not asked on this firmware |
| Transport | a WiNet-S on WLAN, by the owner; 6100 refused, the dongle did not name itself |
| Battery | an [SBR096](../entities/device-sbr-battery.md) at unit 2, 7.1 % at the reading |
| Other pollers | iSolarCloud |

## What the runs watched

- **EMS heartbeat ([13080](../entities/register-13080.md))**: a 1255 W forced charge (1250 W commanded) ended 39 to
  41 s after 40 s was written.
- **Site import limit ([32998](../entities/register-32998.md))**: a 2000 W cap took import from 2651.5 W to 1966.5 W,
  2655 W after.
- **Global MPP scan**: tracker 1 went from 451 V to 274 V.
- A restart: stop after 4 s, running again after 273 s.
- The three join `SAPPHIRE-H_01011.95.01` in `CONFIRMED_ON_FIRMWARE`
  (`src/sungrow_modbus/hybrid_inverter/capabilities.py`): each is an effect the house showed, which a dongle's stale
  readback cannot fake.
- **Not the discharge schedule.** Its check could not tell, with nothing to stop; the feature report's "confirmed" for
  it rests on the weekend switch's write path through the dongle, which is a readback, not a watched battery stop.
