---
type: source
title: sbh100-400-user-manual-ver15.md
source_path: raw/sbh100-400-user-manual-ver15.md
ingested: '2026-12-18'
created: '2026-12-18'
tags: [battery, sbh, specification, power-limit]
---

# Sungrow's SBH100-400 user manual, Ver15, and datasheet V3.1

`raw/sbh100-400-user-manual-ver15.md` records Sungrow's *SBH100-400 User Manual*,
UEN-Ver15-202509, and its German datasheet Version 3.1 (2024). The PDFs stay local;
where they were found is on
[where Sungrow's documents are](../queries/where-are-sungrows-documents.md).

| Fact | Value |
| --- | --- |
| Registers, unit ids | **none** |
| Current | 50 A continuous, every model |
| Voltages and nominal powers | those of `MODELS` in `src/sungrow_modbus/battery/power.py` |
| Versions | V11 standard, charges from 0 C; V12 heating, charges from -20 C, Europe only |
| In parallel | up to 4 equal V11 racks; a V12 alone |
| In Europe | for the SH-T only |

It touches the [SBH battery](../entities/device-sbh-battery.md) page.
