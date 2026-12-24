---
type: source
title: sh15t-b000v000p069-3p-jusmop-anon-40178079973-battery-sbr224-winet-wlan.json
source_path: ../device-diagnosis/results/inverter/sh15t-b000v000p069-3p-jusmop-anon-40178079973-battery-sbr224-winet-wlan.json
ingested: '2026-12-24'
created: '2026-12-24'
tags:
  - diagnosis
  - sh15t
  - pearl-h-b000-v000-p069
  - jusmop
  - winet
  - sbr
---

# SH15T, B000.V000.P069, jusmop, an SBR224, through a WiNet-S over WLAN

Read 2026-12-24 at 07:50:58 UTC by the integration's diagnosis (schema 34), from Home Assistant, with this entry's
polling held off for the block read test; it carries one extended capability test run (08:00 UTC) and 273 recorded
polls from 03:17 to 07:49 UTC. Posted in #786 by jusmop. Source:
`device-diagnosis/results/inverter/sh15t-b000v000p069-3p-jusmop-anon-40178079973-battery-sbr224-winet-wlan.json`.
**The first reading on [P069](../entities/firmware-pearl-h-b000-v000-p069.md).**

| | |
| --- | --- |
| Installation | [jusmop](../entities/installation-jusmop.md) |
| Model | [SH15T](../entities/device-sh-t.md), type code `0x0E25`, 15 kW, three-phase 3P4L |
| Firmware | `PEARL-H_B000.V000.P069`, version 1 `PEARL-H_01011.01.43`, version 2 `PEARL-H_03011.01.43` |
| Communication module | WiNet-S, `WINET-SV300.001.03.P032`, over WLAN by the owner; 6100 refused |
| Battery | [SBR](../entities/device-sbr-battery.md) `SBRBCU-S_22011.01.30`, 5639 = 22.4 kWh, at 100 %; the pack at unit 2 answered no cell readings |
| PV | 6817 W at the run on three trackers; MPPT4 0 V in 273 daylight polls |
| Running state | 0x8100, Derating Running, in every poll |
| EMS | 13050 = 0 (self-consumption) |
| Export limit | off (13087 = 0x55), 15000 W held, ratio 100 % |
| [31211](../entities/register-31211.md), 13018, 13017 | 0x55, 0x55, 0x55 |
| [32998](../entities/register-32998.md) | 43.47 kW, as on most SH-T |

## The daily import and export counters stand still

The owner: *Daily exported energy* and *Daily imported energy* read 0. The dump agrees: 13036 and 13045 read 0 at
15:50 local time, against 37.0 kWh imported (13037-13038) and 1890.2 kWh exported (13046-13047) in all.

- **The plausibility check *daily counters keep up with the totals* caught it**: 13045 stood at 0 kWh while 13046-13047
  rose 1.0 kWh, five times between 12:38 and 15:18 local time.
- *Meter against export power* matched (ratio 1.000 over 240 polls) and the house exported up to about 1 kW, so the
  export happened; the daily register does not count it.
- **Export *from PV* counts**: total against daily matched over three trails (13005 and its total), as did PV
  generation and direct consumption.
- So *Daily exported energy*, *Daily imported energy* and the house's *Daily consumed energy*, which is computed from
  them (`Derived._consumed`, `src/sungrow_modbus/hybrid_inverter/derived.py`), are wrong here; the totals are right.
- The second SH-T through WiNet-S `P032` with daily export at 0, after two readings on P071
  ([the SH-T page](../entities/device-sh-t.md)), and the first where the totals were seen to move meanwhile.

## The capability test

Through the dongle, so every readback is the dongle's (`direct_connection` false).

- **[PV generation cut](../entities/register-31211.md): confirmed**, 7580 W before, 30 W during, 7411 W after. P069 joins
  `CONFIRMED_ON_FIRMWARE` (`src/sungrow_modbus/hybrid_inverter/capabilities.py`).
- **[13074](../entities/register-13074.md) stores a written word as handed**: the probe wrote the held 15000 back and it was
  accepted, where 150000 W multiplied would be refused. P069 joins `WRITE_SCALE_ON_FIRMWARE` at 1.
- **[33209](../entities/register-33209.md) refused its own word 1** with 0x04 by 0x06 and 0x10 alike, so no charge window
  was written, as on P071 and P067.
- Forced discharge: could not tell, 362 W against 1250 W commanded with the battery at 100 %.
- EMS mode options 2, 3 and 4 taken; backup mode, load control and the weekend discharge enable took their own words;
  feed-in ratio 99 % taken; 51 % to 13059 and 101 % to 13058 refused through the dongle (not evidence).
- The restart: stopped after 2 s, running again after 153 s, the settings intact.
- Everything written was put back; the house's charge and discharge limits (30000 W, 15000 W, above the 11340 W the
  battery allows) were not written.
