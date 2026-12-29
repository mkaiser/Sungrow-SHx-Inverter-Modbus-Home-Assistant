---
type: entity
title: Installation ScotchlineHome
tags: [installation, scotchlinehome]
created: '2026-12-28'
---

# Installation ScotchlineHome

An [SH5K-30](device-sh-k.md) with five third-party battery modules (about 20 kWh) and a second, non-Sungrow PV
inverter on the same supply, read over the inverter's own LAN port, with another Home Assistant integration polling
the inverter beside this one. Posted in #786. The only K-family installation read, twice, the second time
with that integration off and an extended test.

- **Up to 1.0.12 the integration has half its readings and no battery here**: one block the machine never answers empties
  the fast input component, battery voltage with it
  ([the diagnosis](../sources/sh5k-30-1p-scotchlinehome-anon-360583-battery-unknown-direct-lan-summary.md)); T-321 (K family silent block).
- The owner wants to charge and discharge by price. The EMS modes were taken; the battery's own checks wait for a
  version that grants the battery ([the test](../sources/sh5k-30-1p-scotchlinehome-anon-360583-battery-unknown-direct-lan-2-summary.md)).
- By the owner, battery settings made in iSolarCloud do not last, those made at the inverter's display do.

## Diagnoses

- [SH5K-30, ScotchlineHome, the second reading, with an extended test](../sources/sh5k-30-1p-scotchlinehome-anon-360583-battery-unknown-direct-lan-2-summary.md)
- [SH5K-30, ScotchlineHome, over the inverter's LAN port](../sources/sh5k-30-1p-scotchlinehome-anon-360583-battery-unknown-direct-lan-summary.md)
