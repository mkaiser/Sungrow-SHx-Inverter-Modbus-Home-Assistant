---
type: entity
title: Installation KuzonCode
tags: [installation, kuzoncode]
created: '2026-12-14'
---

# Installation KuzonCode

A single-phase [SH10RS](device-sh-rs.md) on [P073](firmware-sunstone-h-b000-v002-p073.md) with an
[SBH300](device-sbh-battery.md) and no PV of its own, through a [WiNet-S](device-winet-s.md) on WiFi. The meter is
an [EnergyBridge](device-energybridge.md) (EB80S) for whole-home backup, at unit 3, with a SolaX of about 5 kW
AC-coupled on its channel 2. The owner reported the bridge and its point table in #806 and ran the first diagnosis
that reads one.

- **The bridge's map holds** on every field the integration reads.
- **The inverter's load reads negative** while the SolaX feeds the battery: 13008 leaves channel 2 out.

## Diagnoses

- [SH10RS, B000.V002.P073, KuzonCode, an SBH300 and an EnergyBridge through a WiNet-S2 on WiFi](../sources/sh10rs-b000v002p073-1p-kuzoncode-anon-29001730873-battery-sbh300-winet-wlan-summary.md)
