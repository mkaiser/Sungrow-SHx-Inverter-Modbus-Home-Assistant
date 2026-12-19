---
type: source
title: wallbox-logger-and-integrator-guides.md
source_path: raw/wallbox-logger-and-integrator-guides.md
ingested: '2026-12-19'
created: '2026-12-19'
tags: [wallbox, logger, ihomemanager, specification]
---

# Sungrow's smaller wallbox, Logger, iHomeManager and integrator documents

`raw/wallbox-logger-and-integrator-guides.md` records the AC22E-01 manual and datasheet, the EV Power
Guide, the Logger3000 manual, the Logger1000 guides and compatibility list, the COM100 manual, the
iHomeManager datasheet and transfer guide, an integrator's guide and a meter note. The PDFs stay
local; where they were found is on
[where Sungrow's documents are](../queries/where-are-sungrows-documents.md).

| Fact | Value |
| --- | --- |
| Registers | **none** |
| A Logger takes Modbus power commands | only with its active control mode on *Remote power control* |
| AC22E-01 modes without an iHomeManager | on an SH-RT's RS485 only |
| AC22E-01 stops at | 276 V, 184 V, 63 Hz, 47 Hz, 35 A; derates above 40 C |
| iHomeManager | up to 50 kW; forwards Modbus on RS485 too |
| Logger1000 compatibility list, 2024 | SG inverters only |

It touches the [Logger](../entities/device-logger.md), [wallbox](../entities/device-wallbox.md) and
[iHomeManager](../entities/device-ihomemanager.md) pages.
