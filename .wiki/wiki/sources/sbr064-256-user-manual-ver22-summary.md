---
type: source
title: sbr064-256-user-manual-ver22.md
source_path: raw/sbr064-256-user-manual-ver22.md
ingested: '2026-12-18'
created: '2026-12-18'
tags: [battery, sbr, specification, power-limit]
---

# Sungrow's SBR064-256 user manual, Ver22

`raw/sbr064-256-user-manual-ver22.md` records Sungrow's *SBR064-256 User Manual*,
UEN-Ver22-202502. The PDF stays local; where it was found is on
[where Sungrow's documents are](../queries/where-are-sungrows-documents.md).

| Fact | Value |
| --- | --- |
| Registers, unit ids | **none** |
| Current | 30 A continuous; **20 A for an SBR064 on an SH-RT** |
| Voltages and rated powers | those of `MODELS` in `src/sungrow_modbus/battery/power.py` |
| In parallel | up to 4, with a combiner box not sold in the EU |
| SoC limits | upper 50-100 %, lower 5-50 % |
| Temperature | charge 0-55 C, discharge -20-55 C |

It touches the [SBR battery](../entities/device-sbr-battery.md) page.
