---
type: source
title: sh25t-b000v000p071-3p-adam-grieger-anon-542140-battery-sungrow-winet-lan-2.json
source_path: ../device-diagnosis/results/inverter/sh25t-b000v000p071-3p-adam-grieger-anon-542140-battery-sungrow-winet-lan-2.json
ingested: '2026-12-30'
created: '2026-12-30'
tags:
  - diagnosis
  - sh25t
  - pearl-h-b000-v000-p071
  - adam-grieger
  - winet
  - energybridge
---

# SH25T on P071, Adam Grieger, read again for #839: two packs read as one

Home Assistant's diagnosis, read 2026-12-30 at 12:45 UTC (schema 35), read only, posted to #839 with the report that
the battery is not recognised as an SBR and the EnergyBridge is not found. Source:
`device-diagnosis/results/inverter/sh25t-b000v000p071-3p-adam-grieger-anon-542140-battery-sungrow-winet-lan-2.json`.
[The first reading](sh25t-b000v000p071-3p-adam-grieger-anon-542140-battery-sungrow-winet-lan-summary.md).

| | |
| --- | --- |
| Installation | [Adam Grieger](../entities/installation-adam-grieger.md) |
| Model | [SH25T](../entities/device-sh-t.md), type code `0x0E28` |
| Inverter firmware | [`PEARL-H_B000.V000.P071`](../entities/firmware-pearl-h-b000-v000-p071.md), version 1 `PEARL-H_01011.01.45` |
| Battery firmware | `SBRBCU-S_22011.01.30` |
| Communication module | `WINET-SV300.001.03.P032`, a WiNet-S2 on Ethernet |
| Battery | two [SBR192](../entities/device-sbr-battery.md); 5639 says 38.4 kWh, 80.2 % |

- **5639 reports the two packs' sum**, which matches no single model within 2 %, so the integration says the battery is
  not an SBR and limits its power by the BMS. T-346 (Parallel stacks power limit) is the fix.
- **One pack read**, at unit 2: the integration that wrote it reads no further pack. The owner names the dongle's
  forwarding addresses: 2 and 3 the packs, 4 the [EnergyBridge](../entities/device-energybridge.md), which this
  integration asked at unit 3 only. The [unit sweep](../concepts/identify-by-what-answers.md) asks both.
