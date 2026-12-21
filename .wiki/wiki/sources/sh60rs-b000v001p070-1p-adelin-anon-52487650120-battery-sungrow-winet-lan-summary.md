---
type: source
title: sh60rs-b000v001p070-1p-adelin-anon-52487650120-battery-sungrow-winet-lan.json
source_path: ../device-diagnosis/results/inverter/sh60rs-b000v001p070-1p-adelin-anon-52487650120-battery-sungrow-winet-lan.json
ingested: '2026-12-21'
created: '2026-12-21'
tags:
  - diagnosis
  - sh60rs
  - sunstone-h-b000-v001-p070
  - adelin
  - winet
  - sbs050
---

# SH6.0RS, B000.V001.P070, adelin, a WiNet-S on Ethernet, three SBS050

Read 2026-12-21 at 08:15 UTC by the integration, schema 33, posted to issue #786, with one capability test run at
08:21 UTC. The first machine on `SUNSTONE-H_B000.V001.P070` and the first [SBS battery](../entities/device-sbs-battery.md).
Source: `device-diagnosis/results/inverter/sh60rs-b000v001p070-1p-adelin-anon-52487650120-battery-sungrow-winet-lan.json`.

| What | Value |
| --- | --- |
| Model | [SH6.0RS](../entities/device-sh-rs.md), type code `0x0D10`, single phase |
| Stand-in serial | `anon-52487650120` |
| Firmware | [`SUNSTONE-H_B000.V001.P070`](../entities/firmware-sunstone-h-b000-v001-p070.md), version 1 `SUNSTONE-H_01011.03.70`, version 2 `SUNSTONE-H_03011.02.49` |
| Communication module | [WiNet-S](../entities/device-winet-s.md), `WINET-SV200.001.00.P045`; 6100 refused |
| Battery | three SBS050-V11, `SBSBCU-S_22011.05.03`, 15.36 kWh at 5639, 105.3 V, BMS 50 A each way |
| [32998](../entities/register-32998.md) | 13.00 kW |
| [31211](../entities/register-31211.md) | 0x55 |
| Other pollers (owner) | evcc and a WiNet extractor, through a Modbus proxy |

## The capability test

One run, 353 W of PV under cloud, the battery at 21.3 %. Everything written was put back; through the dongle that is
the accepted write, not a readback.

- **The site import limit holds**: a 720 W cap took import from 1347 W to 728 W, 1346 W after. 0 and 5001 refused with
  0x04, 5000 taken.
- **The External EMS heartbeat ends a charge**: 40 written, the charge over 40 to 42 s later.
- **The forced charge acts**: 1291 W for 1250 W.
- [13074](../entities/register-13074.md) stores a written word as handed: the probe's acceptance, and 600 read back as 600.
- EMS modes 2, 3 and 4 were taken.
- **Two settings read their old value after a write** through the dongle, 33047 and 13058, and four read the new one.
  33048 read 350 alone and 500 in a block, so it was never written.
- Not watched: the PV cut (353 W of PV, 500 W needed), the export limit (no export), the forced discharge (battery at its
  23 % floor), the charge window (the owner's schedule is on).

## The plausibility checks

Over 16 hours: the power balance and the meter against the export power match. **The daily import counter (13036) stood at
0 while the lifetime one (13037) rose five times by 1.0 kWh** between 23:29 and 08:29, so *Daily imported energy* is not
usable here. Which other [SH-RS](../entities/device-sh-rs.md) do so is on that page.

## Against the code

- P070 joins `CONFIRMED_ON_FIRMWARE` for the import limit and the heartbeat
  (`src/sungrow_modbus/hybrid_inverter/capabilities.py`): both become controls.
- `model_for_capacity` (`src/sungrow_modbus/battery/power.py`) knows no SBS, so the power limit comes from the BMS,
  50 A times the voltage: 5265 W. The inverter took 5365 W; whether it stored it, a dongle cannot say.
- The owner's entity ids changed on the way from the YAML package. That is the setup's *Entity IDs* answer, and the option of
  that name moves them back with their history (`doc/integration_migration.md`, *Changing your mind*).
