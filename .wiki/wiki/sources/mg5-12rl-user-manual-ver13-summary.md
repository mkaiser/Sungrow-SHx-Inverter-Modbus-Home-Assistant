---
type: source
title: mg5-12rl-user-manual-ver13.md
source_path: raw/mg5-12rl-user-manual-ver13.md
ingested: '2026-12-31'
created: '2026-12-31'
tags: [mg, specification, transport, winet-s, dongle]
---

# Sungrow's MG5/6/8/10/12RL user manual, Ver13

`raw/mg5-12rl-user-manual-ver13.md` records how the [MG](../entities/device-mg.md) is reached, from Sungrow's
*User Manual Hybrid Inverter MG5/6/8/10/12RL*, UEN-Ver13-202604, and the MG datasheets. The PDF is not
redistributable; where it was found is on [where Sungrow's documents are](../queries/where-are-sungrows-documents.md).

| Fact | Value |
| --- | --- |
| LAN port on the inverter | **none**: COM1 takes the [WiNet-S2](../entities/device-winet-s.md), whose Ethernet socket is the "Ethernet (optional)" of the datasheet |
| Modbus TCP for a third party | through the WiNet-S2 (the "LAN function", section 6.9) |
| RS485 for a third party | **none offered**: COM2's RS485 is the meter's (A2/B2), the BMS port's RS485 is "reserved" |
| WiNet-S2 software | `WINET-SV300.001.03.P030` or later |
| Registers | none |

So every MG is read through its dongle: what the [WiNet-S page](../entities/device-winet-s.md) lists, the
6100 refusal, the stale readbacks and the two answers by a read's first register, holds on every MG, and no MG
can be compared over a cable.
