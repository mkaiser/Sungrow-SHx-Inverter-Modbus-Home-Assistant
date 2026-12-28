---
type: entity
title: Installation ScotchlineHome
tags: [installation, scotchlinehome]
created: '2026-12-28'
---

# Installation ScotchlineHome

An [SH5K-30](device-sh-k.md) with five third-party battery modules (about 20 kWh) and a second, non-Sungrow PV
inverter on the same supply, read over the inverter's own LAN port, with another Home Assistant integration polling
the inverter beside this one. Posted in #786. The only K-family installation read.

- **The integration has half its readings and no battery here**: one block the machine never answers empties the fast
  input component, battery voltage with it
  ([the diagnosis](../sources/sh5k-30-1p-scotchlinehome-anon-36058321967-battery-unknown-direct-lan-summary.md)); T-321 (K family silent block).
- The owner asks for forced charging and charging schedules; nothing was written on this machine.

## Diagnoses

- [SH5K-30, ScotchlineHome, over the inverter's LAN port](../sources/sh5k-30-1p-scotchlinehome-anon-36058321967-battery-unknown-direct-lan-summary.md)
