---
type: source
title: sh15t-b000v000p069-3p-anonymous-anon-82050831012-battery-sbh150-winet-lan.json
source_path: ../device-diagnosis/results/inverter/sh15t-b000v000p069-3p-anonymous-anon-82050831012-battery-sbh150-winet-lan.json
ingested: '2026-12-27'
created: '2026-12-27'
tags:
  - diagnosis
  - sh15t
  - pearl-h-b000-v000-p069
  - winet-s
  - sbh150
  - diagnostics-download
---

# SH15T on P069, anonymous, an SBH150 through a WiNet-S, after dark

Read 2026-12-26 at 18:22 UTC, read only, with the entry's polling running. From a Home Assistant **diagnostics
download** attached to issue #831 (integration 1.0.8): the committed file is its `data.diagnosis` section, unchanged,
named by `sungrow_modbus.document_label.label_for`. No register dump and no block read test. Its reporter is
`anonymous`. Source:
`device-diagnosis/results/inverter/sh15t-b000v000p069-3p-anonymous-anon-82050831012-battery-sbh150-winet-lan.json`.
The second machine on [P069](../entities/firmware-pearl-h-b000-v000-p069.md).

| | |
| --- | --- |
| Model | [SH15T](../entities/device-sh-t.md), type code `0x0E25` |
| Stand-in serial | `anon-82050831012` |
| Firmware | [`PEARL-H_B000.V000.P069`](../entities/firmware-pearl-h-b000-v000-p069.md), version 1 `PEARL-H_01011.01.43`; battery `SBHBCU-S_22011.04.10` |
| Transport | a [WiNet-S](../entities/device-winet-s.md) on Ethernet, `WINET-SV300.001.03.P032` (owner; measured: 6100 refused) |
| Battery | [SBH150](../entities/device-sbh-battery.md), 15.2 kWh, at 46 %, idle; summary only at unit 2 |
| Export limit | off, 9000 W held, bounds 0-15000 W |
| Backup mode | on, reserve 50 % |

## What it shows

- **All four trackers read 0 V and 0 A after dark**, MPPT3 among them, and the entry's capabilities, resolved at a
  setup after dark, hold no `mppt3`: the download lists `mppt3_voltage`, `mppt3_current`, `mppt3_power` and
  `mppt3_energy` under *requires mppt3*. That is #831: [zero means absent](../concepts/zero-means-absent.md) read a
  night's zeros as a tracker that is not there. The plausibility checks, 3123 observations from 2026-12-24 on, say
  tracker 3 carries a string (a voltage and a current in 434 daylight polls) and tracker 4 none (0 V in the same polls).
- **Daily import and export are counting here**: 13036 reads 38.6 kWh and 13045 0.1 kWh, where
  [jusmop](../entities/installation-jusmop.md)'s P069 behind the same WiNet-S `P032` read 0 for both while the totals
  rose. So P069 with `P032` does not always leave them at 0.
- Refused through the dongle, as on every SH-T: 2613, 2629, 6227, 6596, 5741, 5744.
- The plausibility checks match on 17: power balance 0.968, trackers 0.990, meter against export 1.000.
