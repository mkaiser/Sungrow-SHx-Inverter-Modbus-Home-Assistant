---
type: source
title: sh15t-3p-brucesm-anon-30767206110-battery-sbh400-winet-wlan.json
source_path: ../device-diagnosis/results/inverter/sh15t-3p-brucesm-anon-30767206110-battery-sbh400-winet-wlan.json
ingested: '2026-12-28'
created: '2026-12-28'
tags:
  - diagnosis
  - sh15t
  - pearl-h-01011-01-31
  - brucesm
  - winet
  - sbh
---

# SH15T on PEARL-H 01011.01.31, brucesm, an SBH400, through a WiNet-S over WLAN

Read 2026-12-28 at 03:44:47 UTC by the integration's diagnosis (schema 34) on release 1.0.8, with 37 kept capability
test runs (2026-12-26 11:22 to 2026-12-27 20:15 UTC) and 2592 recorded polls. Posted in #786 by StepsInTime as a Home
Assistant **diagnostics download**: the committed file is its `data.diagnosis` section, unchanged, named by
`sungrow_modbus.document_label.label_for`, so it has no register dump and no block read test. Source:
`device-diagnosis/results/inverter/sh15t-3p-brucesm-anon-30767206110-battery-sbh400-winet-wlan.json`.
**The first reading on [PEARL-H 01011.01.31](../entities/firmware-pearl-h-01011-01-31.md).**

| | |
| --- | --- |
| Installation | [brucesm](../entities/installation-brucesm.md) |
| Model | [SH15T](../entities/device-sh-t.md), type code `0x0E25`, 15 kW, three-phase 3P4L |
| Firmware | version 1 (2582) `PEARL-H_01011.01.31`, version 2 `PEARL-H_03011.01.31`; the probe of 13250 was refused, so no `B000.V000.P0xx` name |
| Communication module | a WiNet-S or WiNet-S2 that did not name itself, over WLAN by the owner; 6100 refused |
| Battery | [SBH400](../entities/device-sbh-battery.md) by the owner, 5639 = 40.55 kWh, at 100 %, SoH 96 %; the pack at unit 2 answered its summary |
| PV | two trackers; MPPT3 and MPPT4 0 V in 1255 daylight polls |
| Running state | 13000 = 0x8200, Dispatch Running, at the reading |
| EMS | 13050 = 0 (self-consumption) |
| Export limit | on (13087 = 0xAA), 15000 W held |
| [31211](../entities/register-31211.md), 30230 | 0x55, 0x55; 13018 reads 0xFFFF |
| [32998](../entities/register-32998.md) | 43.47 kW, as on most SH-T |

## The capability test, 37 runs

Through the dongle, so every readback is the dongle's. Each check's kept verdict:

- **[EMS heartbeat](../entities/register-13080.md): confirmed.** With 40 s written under External EMS a 1249 W charge
  ended by itself between 42 and 44 s (2026-12-26 12:44 UTC). 01.31 joins `CONFIRMED_ON_FIRMWARE`
  (`src/sungrow_modbus/hybrid_inverter/capabilities.py`).
- **[Global MPP scan](../entities/register-30230.md): confirmed.** MPPT1 went from 327 V to 780 V after 0xAA. 01.31
  joins `CONFIRMED_ON_FIRMWARE`.
- **Forced charge and forced discharge: confirmed**, 1249 W and 1250 W against 1250 W commanded, twice each.
- **Export limit under a discharge: confirmed**, 2858 W of export came down to 1247 W under a 1250 W cap, twice.
- **[Site import limit](../entities/register-32998.md): could not tell, three times.** Import fell each time, and each
  time well under the cap: 3248 W to 1987 W under 2670 W, 2092 W to 1346 W under 2420 W, 2061 W to 818 W under
  1420 W. 01.31 does not join `CONFIRMED_ON_FIRMWARE` for it.
- **[PV generation cut](../entities/register-31211.md): nothing measurable happened**, once, at 734 W of PV at
  06:53 local time: total DC power carried on at 734 W. One run in weak light; the control is not offered on 01.31.
- Export limit on PV: nothing measurable, with no export at the time.
- Charge ceiling: could not tell, three times, the charge having ended by itself.
- Discharge windows: the write of 33155 was refused with 0x04, three times; 33209 refused its own word 1 by 0x06 and
  0x10, so no charge window was written.
- 13058, 13100, 33047, 33048, 13074 and 13052 read back as written; 3 % to 13059 was refused through the dongle
  (not evidence).
- EMS mode options 2, 3 and 4 taken; backup mode, load control and the weekend discharge enable took their own words.
- The restart: stopped after 2 s, running again after 145 s, the settings intact.

The download's capability section lists the heartbeat and the MPP scan as *confirmed on this inverter*: the controls
this house's own watched runs unlocked (`capability_test.unlock`).

## The counters

Every plausibility check that had enough to judge matched. 13036 (daily import) read 0 at 14:44 local time with
30.5 kWh exported that day.
