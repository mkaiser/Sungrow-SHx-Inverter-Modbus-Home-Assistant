---
type: source
title: sh20t-b000v000p073-3p-anonymous-anon-50230006211-battery-sungrow-module.json
source_path: ../device-diagnosis/results/inverter/sh20t-b000v000p073-3p-anonymous-anon-50230006211-battery-sungrow-module.json
ingested: '2026-12-21'
created: '2026-12-21'
tags:
  - diagnosis
  - sh20t
  - pearl-h-b000-v000-p073
  - winet
  - sbr224
  - ihomemanager
---

# SH20T, B000.V000.P073, anonymous, two SBR224 under an iHomeManager

Read 2026-12-21 at 03:21:15 UTC (early afternoon there) by the integration 0.1.75, schema 33, read only, posted to issue #786
as a Home Assistant diagnostics download: the `diagnosis` section is committed unchanged, with no register dump and no
block read test. Source: `device-diagnosis/results/inverter/sh20t-b000v000p073-3p-anonymous-anon-50230006211-battery-sungrow-module.json`. The same entry was read again
[14 s later](sh20t-b000v000p073-3p-anonymous-anon-50230006211-battery-sungrow-module-2-summary.md). The first machine on `PEARL-H_B000.V000.P073`, and the first [SH20T](../entities/device-sh-t.md)
with [SBR](../entities/device-sbr-battery.md) packs.

| What | Value |
| --- | --- |
| Firmware | `PEARL-H_B000.V000.P073`, version 1 `PEARL-H_01011.01.47`, version 2 `PEARL-H_03011.01.47` |
| Communication module | WiNet-S2, `WINET-SV300.001.03.P036`; 6100 refused |
| Battery | `SBRBCU-S_22011.01.30`; the dongle's mDNS record names two SBR224, at units 2 and 3; 5639 reads 44.8 kWh |
| Battery limits | 33047 = 30000 W, 33048 = 20000 W |
| PV | 11.1 kW on three trackers; MPPT4 answers 0 V |
| EMS | 13050 = 3 (External EMS), 13051 = 0xAA (charge) at 5390 W, 13080 = 850; the battery takes 5392 W |
| [31211](../entities/register-31211.md), 13018 | 0x55, 0x55 |
| [32998](../entities/register-32998.md) | 43.47 kW, as on most SH-T |
| Export limit | off (13087 = 0x55), 20000 W held |
| Forced-charging window | on, 11:00 to 14:00, target 100 % |

- **Every grid register reads 0** while the inverter puts out 5.4 kW: the load (13008), the meter and its phases, export,
  and the daily and lifetime import and export. An [iHomeManager](../entities/device-ihomemanager.md) is on the network,
  and 13050 = 3 says something outside drives the inverter.
- **The PV counters go on, and add up**: 65.4 kWh of PV today is 8.5 used directly, 29.8 into the battery and 27.1 exported
  from PV; over the lifetime 867.4 is 285.3 + 181.7 + 400.4. So export *from PV* is counted where total export stays 0.
- **The battery's lifetime totals are not this inverter's**: 17637.0 kWh charged and 17065.8 discharged beside 867.4 kWh of
  PV ever generated and 181.7 kWh charged from it. They came with the packs.
- **The dongle refuses** 5741, 5744, 2629, 2613, 6227 and 6596, as on P071 and P067. The pack at unit 2 answers its summary
  only.

## Against the code

- The zeros are what `Derived.grid_unmeasured` was built for (`src/sungrow_modbus/hybrid_inverter/derived.py`): its
  condition holds here, so the load and the grid read unavailable, not 0 W. The download does not carry entity states.
- P073 is in no `CONFIRMED_ON_FIRMWARE` set, so the PV cut, the import limit, the discharge windows and forced startup are
  readings here. A capability test is what changes that; under an iHomeManager it competes with the manager's writes.
- `src/sungrow_modbus/network_names.py` calls the iHomeManager's mDNS record `unknown`: T-226 (iHomeManager over mDNS).
