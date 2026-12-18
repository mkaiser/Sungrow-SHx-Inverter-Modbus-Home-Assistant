---
type: source
title: energybridge-datasheet-and-guide-ver13.md
source_path: raw/energybridge-datasheet-and-guide-ver13.md
ingested: '2026-12-18'
created: '2026-12-18'
tags: [energybridge, eb80s, eb80t, specification]
---

# Sungrow's EnergyBridge datasheet and quick guide

`raw/energybridge-datasheet-and-guide-ver13.md` records Sungrow's *EB80S/EB80T*
datasheet Version 1 (2026) and *Quick Installation Guide* QIEN-Ver13-202606, read
whole. The PDFs stay local; where they were found is on
[where Sungrow's documents are](../queries/where-are-sungrows-documents.md).

| Fact | Value |
| --- | --- |
| Registers, unit ids, device codes | **none** |
| EB80S / EB80T | single-phase with one SH5.0-10RS / three-phase with one SH5-25T |
| EV charger in the same system | not supported |
| RS485 | to the inverter's Meter port |
| The inverter's DO relay (NO, or NO2) and RSD input | taken over by the bridge, original function off |
| Closes again after an outage | 1 to 10 minutes after the grid returns |
| CT2 | a third-party PV inverter only; a Sungrow one reports through its module |
| Minimum firmware | by family, in the raw note |

It touches the [EnergyBridge](../entities/device-energybridge.md) and
[wallbox](../entities/device-wallbox.md) pages.
