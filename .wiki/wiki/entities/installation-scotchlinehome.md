---
type: entity
title: Installation ScotchlineHome
tags: [installation, scotchlinehome]
created: '2026-12-28'
---

# Installation ScotchlineHome

An [SH5K-30](device-sh-k.md) with five third-party battery modules (about 20 kWh) and a second, non-Sungrow PV
inverter on the same supply, read over the inverter's own LAN port, with another Home Assistant integration polling
the inverter beside this one. Posted in #786. Read three times: the second time with that integration off and an extended test, the third on 1.2.0b3.

- **Up to 1.0.12 the integration has half its readings and no battery here**: one block the machine never answers empties
  the fast input component, battery voltage with it
  ([the diagnosis](../sources/sh5k-30-1p-scotchlinehome-anon-360583-battery-unknown-direct-lan-summary.md)); T-321 (K family silent block).
- The owner wants to charge and discharge by price. The EMS modes were taken; the battery's own checks wait for a
  version that grants the battery ([the test](../sources/sh5k-30-1p-scotchlinehome-anon-360583-battery-unknown-direct-lan-2-summary.md)).
- By the owner, battery settings made in iSolarCloud do not last, those made at the inverter's display do.
- **On 1.2.0b3 the battery is granted**, and by the owner forced charge and discharge work. Battery power, the meter's
  power and the grid frequency read all ones (-1 W, 655.35 Hz), which 1.2.0b3 showed as values and the integration now
  reads as none: T-388 (K family all-ones readings) ([the third reading](../sources/sh5k-30-1p-scotchlinehome-anon-360583-battery-unknown-direct-lan-3-summary.md)).
- A forced discharge on 2027-01-01 ran the battery from 100 % to 0 % with 9.9 kWh counted against about 20.5 kWh
  nominal, the level falling from 15 % to 0 % at once, by the owner (`.wiki/raw/github-786-839-844-2027-01-02.md`).

## Diagnoses

- [SH5K-30, ScotchlineHome, the third reading, on 1.2.0b3](../sources/sh5k-30-1p-scotchlinehome-anon-360583-battery-unknown-direct-lan-3-summary.md)
- [SH5K-30, ScotchlineHome, the second reading, with an extended test](../sources/sh5k-30-1p-scotchlinehome-anon-360583-battery-unknown-direct-lan-2-summary.md)
- [SH5K-30, ScotchlineHome, over the inverter's LAN port](../sources/sh5k-30-1p-scotchlinehome-anon-360583-battery-unknown-direct-lan-summary.md)
