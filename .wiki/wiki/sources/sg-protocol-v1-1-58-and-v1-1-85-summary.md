---
type: source
title: sg-protocol-v1-1-58-and-v1-1-85.md
source_path: raw/sg-protocol-v1-1-58-and-v1-1-85.md
ingested: '2026-12-14'
created: '2026-12-14'
tags: [specification, string-inverter, device-types, meter]
---

# Sungrow's SG protocol V1.1.58 and V1.1.85

`raw/sg-protocol-v1-1-58-and-v1-1-85.md` records what Sungrow's string
inverter protocol says past V1.1.53, the map's base: V1.1.58 (2023-09-11,
English) and V1.1.85 (2026-03-27, Chinese, the newest found). Neither PDF is
redistributable; where they are is on
[where Sungrow's documents are](../queries/where-are-sungrows-documents.md).

| Fact | Value |
| --- | --- |
| Registers added since V1.1.53 | none |
| Removed by V1.1.85 | 7037-7044, 5194-5199, holding 32569/32570: the utility (HX, HV) models' |
| Input 5083-5100 (meter block) | documented for SG2.0-10RS, RS-L2, SG3.0-25RT, RT-P2, with a meter wired to the inverter, not through a Logger1000; matches the map |
| Holding 5010, 5011, 5015 (export limit) | documented for the same models; **not read by the map** |
| Type codes the map lacked | 139, now in `MODELS` (`src/sungrow_modbus/string_inverter/registers.py`) |
| RT | a second, Australian set of codes, 0x247D-0x2489; the old codes also called SG..RT-20 |
| 0x2C12 | SG100CX-JP; SG100CX is 0x2C05 in V1.1.85 |

- It gives the [SG-RT](../entities/device-sg-rt.md)'s meter readings a
  document, where only the YAML source's note and diagnoses stood.
