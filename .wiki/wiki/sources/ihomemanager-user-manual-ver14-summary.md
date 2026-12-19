---
type: source
title: ihomemanager-user-manual-ver14.md
source_path: raw/ihomemanager-user-manual-ver14.md
ingested: '2026-12-19'
created: '2026-12-19'
tags: [ihomemanager, port-516, specification, wallbox]
---

# Sungrow's iHomeManager user manual, German, Ver14

`raw/ihomemanager-user-manual-ver14.md` records the German manual; mounting and safety only
skimmed. The PDF stays local; where it was found is on
[where Sungrow's documents are](../queries/where-are-sungrows-documents.md).

| Fact | Value |
| --- | --- |
| Registers | **none** |
| To a WiNet-S2 or charger | Modbus TCP on port 516 with TLS |
| Devices | at most 5 inverters, 1 charger, 1 heat pump |
| Inverters listed | SH5.0-10RT-20, SH5-25T, SG5.0-20RT and -P2 |
| Charger phases | one phase between 1.38 and 4.14 kW on PV surplus, three above |
| Reserve recharge | an emergency charge from about 2 % under the off-grid reserve up to it |

It touches the [iHomeManager](../entities/device-ihomemanager.md) and
[wallbox](../entities/device-wallbox.md) pages.
