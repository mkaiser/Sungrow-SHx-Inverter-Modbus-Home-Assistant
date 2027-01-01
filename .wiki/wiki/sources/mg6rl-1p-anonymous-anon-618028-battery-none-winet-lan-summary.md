---
type: source
title: mg6rl-1p-anonymous-anon-618028-battery-none-winet-lan.json
source_path: ../device-diagnosis/results/inverter/mg6rl-1p-anonymous-anon-618028-battery-none-winet-lan.json
ingested: '2027-01-01'
created: '2027-01-01'
tags:
  - diagnosis
  - mg6rl
  - mg
  - barite-h-b001-v001-p021
  - winet-s2
  - read-only
  - cluster
  - no-battery
---

# MG6RL on BARITE-H P021, anonymous, a cluster slave without a battery

Home Assistant's diagnosis on 1.2.0b1, read 2027-01-01 at 02:55 UTC (schema 36), read only, at night. Posted to #786 together
with [the master's](mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-4-summary.md). Source: `device-diagnosis/results/inverter/mg6rl-1p-anonymous-anon-618028-battery-none-winet-lan.json`.

| | |
| --- | --- |
| Model | [MG6RL](../entities/device-mg.md), type code `0x0D28`, single phase |
| Stand-in serial | `anon-618028` |
| Firmware | [`BARITE-H_B001.V001.P021`](../entities/firmware-barite-h-b001-v001-p021.md), version 1 `BARITE-H_01011.01.21`, version 2 `BARITE-H_03011.01.21`, as the master |
| Transport | a [WiNet-S2](../entities/device-winet-s.md) of its own, on the LAN |
| Battery | none; 5639, 13023 and the battery's voltage read 0 |
| State | Standby (0x1400), cluster slave: 33500 0xAA, 33501 161 |

- **Each inverter of this cluster has its own dongle and answers at unit 1 there**, so the two are two addresses, not two
  units behind one.
- **The slave's load, meter and import counters read 0**: 13008, 5601 and `total_imported_energy`. Its PV total is 1.1 kWh.
- **Eleven of 487 holding registers read 0 alone and a value in a block**: the master's nine, and 31221 and 33050, both 85
  in a block.
- **Fault words stayed 0 in a second kind of fault** (owner, #786): a grounding cable fault, 106 in iSolarCloud, on
  31 December at 15:18, while 13000 read Fault. T-028 (Fault words in fault).
- 36 of 40 blocks answered, and 2613, 2629, 6227 and 6596 refused.
