---
type: entity
title: Installation Adam Grieger
tags: [installation, adam-grieger]
created: '2026-12-28'
---

# Installation Adam Grieger

An [SH25T](device-sh-t.md) on [P071](firmware-pearl-h-b000-v000-p071.md) with two [SBR192](device-sbr-battery.md)
(38.4 kWh), an EnergyBridge EB80T as its meter and three strings, read through a [WiNet-S2](device-winet-s.md) on
Ethernet, polled by one Home Assistant. Posted in #786.

- The PV cut, the global MPP scan and a restart were watched; the export limit was not written, its write scale
  undetermined at a held 15000 W
  ([the diagnosis](../sources/sh25t-b000v000p071-3p-adam-grieger-anon-542140-battery-sungrow-winet-lan-summary.md)).

- Read again for #839 (2026-12-30): two packs read as one 38.4 kWh battery that matches no model, and the EB80T is at
  unit 4, where it was not asked ([the second reading](../sources/sh25t-b000v000p071-3p-adam-grieger-anon-542140-battery-sungrow-winet-lan-2-summary.md)).

- The third reading, on 1.2.0b2 (2027-01-02): both stacks are devices of their own, unit 2 and unit 3, the EB80T
  answers at unit 4, and the clock took a write through the WiNet-S2; the BMS limits of 30 A each way, with Sungrow's
  chart, contradicted the linear limit for parallel stacks, which now give way to the BMS's figure, T-346 (Parallel
  stacks power limit)
  ([the third reading](../sources/sh25t-b000v000p071-3p-adam-grieger-anon-542140-battery-sungrow-winet-lan-3-summary.md)).

## Diagnoses

- [SH25T, P071, Adam Grieger, the third reading: both stacks, the clock](../sources/sh25t-b000v000p071-3p-adam-grieger-anon-542140-battery-sungrow-winet-lan-3-summary.md)
- [SH25T, P071, Adam Grieger, read again for #839](../sources/sh25t-b000v000p071-3p-adam-grieger-anon-542140-battery-sungrow-winet-lan-2-summary.md)
- [SH25T, B000.V000.P071, Adam Grieger, two SBR192 through a WiNet-S2](../sources/sh25t-b000v000p071-3p-adam-grieger-anon-542140-battery-sungrow-winet-lan-summary.md)
