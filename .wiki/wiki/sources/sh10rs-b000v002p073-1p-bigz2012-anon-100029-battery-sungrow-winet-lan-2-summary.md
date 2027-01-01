---
type: source
title: sh10rs-b000v002p073-1p-bigz2012-anon-100029-battery-sungrow-winet-lan-2.json
source_path: ../device-diagnosis/results/inverter/sh10rs-b000v002p073-1p-bigz2012-anon-100029-battery-sungrow-winet-lan-2.json
ingested: '2027-01-01'
created: '2027-01-01'
tags:
  - diagnosis
  - sh10rs
  - sunstone-h-b000-v002-p073
  - bigz2012
  - winet-s2
  - read-only
  - battery
---

# SH10RS, B000.V002.P073, bigz2012: a second battery stack read at unit 3

The terminal diagnosis on library 1.1.0, read 2027-01-01 at 11:05 UTC (schema 35), read only, at night. Posted to #786
for #839. Source: `device-diagnosis/results/inverter/sh10rs-b000v002p073-1p-bigz2012-anon-100029-battery-sungrow-winet-lan-2.json`. The machine is on
[the first P073 reading](sh10rs-b000v002p073-1p-bigz2012-anon-100029-battery-sungrow-winet-lan-summary.md); firmware, WiNet-S2 and batteries are unchanged.

| | |
| --- | --- |
| Installation | [bigz2012](../entities/installation-bigz2012.md) |
| Model | [SH10RS](../entities/device-sh-rs.md), stand-in `anon-100029` |
| Firmware | [`SUNSTONE-H_B000.V002.P073`](../entities/firmware-sunstone-h-b000-v002-p073.md) |
| Battery | two [SBR224](../entities/device-sbr-battery.md) in parallel, 5639 reads 44.8 kWh |
| Transport | a wired [WiNet-S2](../entities/device-winet-s.md), `WINET-SV300.001.03.P036`; no LAN port of its own (owner) |

## The second stack answers at unit 3, in the first one's map

The first document with `battery_pack.further_packs`. Both stacks were discharging, the inverter at 3251 W:

| | Unit 2 | Unit 3 | The inverter |
| --- | --- | --- | --- |
| Current | 3.6 A | 3.3 A | 6.7 A |
| Voltage | 457.8 V | 458.3 V | 456.5 V |
| State of charge | 50.6 % | 51.4 % | 51.7 % |
| State of health | 96 % | 96 % | 96 % |
| Total charge | 11,526.4 kWh | 11,401.1 kWh | 16,373.9 kWh |
| Total discharge | 11,363.0 kWh | 10,997.5 kWh | 22,360.2 kWh |

- **The values are two stacks, not one answered twice**: the currents differ and add up to the inverter's 6.7 A.
- **The cells and modules blocks are refused with 0x02 on both**, as on every WiNet-S path.
- The mDNS record names both again: `battery1` at 2 and 200, `battery2` at 3 and 201. Unit 3 refused the wallbox serial
  and the meter's device code, unit 4 stayed silent.

## The stacks' counters prove the missing wrap

The two stacks charged **22,927.5 kWh** together. The inverter's `total_battery_charge` reads 16,373.9 kWh, and one wrap
of its low word (6,553.6 kWh) more is **22,927.5 kWh**, equal to the last digit. So
[13042](../concepts/a-million-kwh-is-not-a-reading.md) is one short, measured and no longer only inferred. The discharge
needs no correction: 22,360.5 kWh from the stacks against 22,360.2 kWh.

Otherwise as before: 36 blocks answered, 2613, 2629, 6227 and 6596 refused; no link drop.
