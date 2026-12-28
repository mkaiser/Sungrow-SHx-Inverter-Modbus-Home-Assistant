---
type: source
title: sh25t-b000v000p071-3p-adam-grieger-anon-54214095743-battery-sungrow-winet-lan.json
source_path: ../device-diagnosis/results/inverter/sh25t-b000v000p071-3p-adam-grieger-anon-54214095743-battery-sungrow-winet-lan.json
ingested: '2026-12-28'
created: '2026-12-28'
tags:
  - diagnosis
  - sh25t
  - pearl-h-b000-v000-p071
  - adam-grieger
  - winet
  - sbr
  - energybridge
---

# SH25T, B000.V000.P071, Adam Grieger, two SBR192, through a WiNet-S2 wired

Read 2026-12-28 at 01:07:28 UTC by the integration's diagnosis (schema 34), from Home Assistant, with this entry's
polling held off for the block read test; it carries one extended capability test run (01:15 UTC) and 10 recorded
polls. Posted in #786 by apgrieger. Source: `device-diagnosis/results/inverter/sh25t-b000v000p071-3p-adam-grieger-anon-54214095743-battery-sungrow-winet-lan.json`. The upload was named
`...-battery-sbr192-winet-lan.json`; it is committed under the name the document derives
(`sungrow_modbus.document_label.label_for`, held by `tests/test_document_filenames.py`): 5639 reads 38.4 kWh, two
stacks, which is no single model's capacity.

| | |
| --- | --- |
| Installation | [Adam Grieger](../entities/installation-adam-grieger.md) |
| Model | [SH25T](../entities/device-sh-t.md), type code `0x0E28`, 25 kW, three-phase 3P4L |
| Firmware | [`PEARL-H_B000.V000.P071`](../entities/firmware-pearl-h-b000-v000-p071.md), version 1 `PEARL-H_01011.01.45`, version 2 `PEARL-H_03011.01.45` |
| Communication module | WiNet-S2, `WINET-SV300.001.03.P032`, wired by the owner; 6100 refused |
| Battery | two [SBR192](../entities/device-sbr-battery.md) by the owner, `SBRBCU-S_22011.01.30`, 5639 = 38.4 kWh, at 94.9 %; the pack at unit 2 answered its summary and no cell readings |
| Meter | an EnergyBridge EB80T by the owner; 5741 and 5744 refused through the dongle |
| PV | 13996 W at the run on three trackers; MPPT4 0 V |
| Running state | 0x0000, Running, in all 10 polls |
| EMS | 13050 = 0 (self-consumption) |
| Export limit | off (13087 = 0x55), 15000 W held, ratio 60 % |
| [31211](../entities/register-31211.md), 13018, 30230 | 0x55, 0x55, 0x55 |
| [32998](../entities/register-32998.md) | 43.47 kW, as on most SH-T |

## What did not answer

2629, 2613 and the history from 6227 and 6596 refused with 0x02 in 3 of 3 rounds, as a
[WiNet-S](../entities/device-winet-s.md) refuses them everywhere.

## The capability test

Through the dongle, so every readback is the dongle's (`direct_connection` false). Outcome 3.

- **[PV generation cut](../entities/register-31211.md): confirmed**, 13878 W before, 53 W during, 13845 W after, as
  on P071 before.
- **[Global MPP scan](../entities/register-30230.md): confirmed**, MPPT1 went from 445 V to 306 V after 0xAA, here through a
  dongle.
- **The restart**: stopped after 2 s, running again after 149 s, the settings intact.
- Forced discharge: could not tell. 1254 W against 1250 W commanded, but the battery was discharging 431 W before and
  0 W after, so the check read the house as having drifted.
- **[13074](../entities/register-13074.md) was not written**: at 15000 W with bounds 0-25000 W no word tells the two write
  scales apart without setting a new limit, so the probe did not ask, and the export limit checks and the feed-in ratio
  write were left out with it.
- **33209 refused its own word 1** with 0x04 by 0x06 and 0x10 alike, so no charge window was written, as on P071
  before.
- EMS mode options 2, 3 and 4 taken; backup mode, load control and the weekend discharge enable took their own words;
  51 % to 13059 and 101 % to 13058 refused through the dongle (not evidence).
- Not run for the battery at 94.9 %: the forced charge, the charge ceiling, the site import limit and the EMS
  heartbeat. The house's charge and discharge limits (18540 W, above the 12015 W the integration takes the pack to
  allow) were not written.
- Everything written was put back.
