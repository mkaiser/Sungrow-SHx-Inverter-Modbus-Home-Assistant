---
type: entity
title: Installation Josch
tags: [installation, josch, wallbox, ac011e-01]
created: '2027-01-01'
---

# Installation Josch

An [SH6.0RT-V112](device-sh-rt.md) on [P023](firmware-sapphire-h-b001-v000-p023.md) with an [SBR096](device-sbr-battery.md) and an
[AC011E-01](device-wallbox.md) on RS485-1, read through a [WiNet-S](device-winet-s.md) on Ethernet. Posted in discussion #828.

- **The car followed the inverter's EV charger block**: 10 A, a stop and a start, run from the inverter's own entry. The first
  watched on P023, and the first through a WiNet-S alone
  ([the diagnosis](../sources/sh60rt-v112-b001v000p023-3p-josch-anon-120547-battery-sbr096-winet-lan-summary.md)).
- **The wallbox has no Modbus at its own address**: 502, 516 and 443 refused, on the firmware the app shows as
  `AC011K-AE-25_V1.7.186`, its newest ([the reports](../sources/ac011e-01-own-address-2026-12-30-summary.md)).
- Starting 1.1.0 took 31 s, by the owner's account; T-364 (Slow start with sub-devices).

## Diagnoses

- [SH6.0RT-V112, B001.V000.P023, Josch, an AC011E-01 charging a car behind a WiNet-S](../sources/sh60rt-v112-b001v000p023-3p-josch-anon-120547-battery-sbr096-winet-lan-summary.md)
