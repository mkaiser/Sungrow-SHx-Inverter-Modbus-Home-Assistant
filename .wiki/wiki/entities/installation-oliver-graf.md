---
type: entity
title: Installation oliver-graf
tags: [installation, oliver-graf]
created: '2026-12-21'
---

# Installation oliver-graf

An [SH25T](device-sh-t.md) on [P071](firmware-pearl-h-b000-v000-p071.md) with an [SBH400](device-sbh-battery.md) and 29.9 kWp on three
trackers, read over RS485 through a Waveshare gateway, with a WiNet-S2 fitted beside it. The backup output feeds most of
the house. The first SH-T here without a module in the path ([the reading](../sources/sh25t-b000v000p071-3p-oliver-graf-anon-11291759090-battery-sbh400-meter-direct-lan-summary.md)).

- The inverter's battery counters say more was discharged than charged; the battery's own do not.
- **The first capability test of an SH-T without a dongle** ([second reading](../sources/sh25t-b000v000p071-3p-oliver-graf-anon-11291759090-battery-sbh400-meter-direct-lan-2-summary.md)): seven settings stored as written, the PV
  cut acts, the forced-charging schedule refuses. A forced charge did not start within 28 s from a discharging battery, and acted
  minutes later from a charging one.
- Still to measure here: the forced discharge, the export limit and the import limit, which need a fuller battery and export.

## Diagnoses

- [SH25T, B000.V000.P071, Oliver Graf, over RS485](../sources/sh25t-b000v000p071-3p-oliver-graf-anon-11291759090-battery-sbh400-meter-direct-lan-summary.md)
- [SH25T, B000.V000.P071, Oliver Graf, over RS485, second reading: the extended test](../sources/sh25t-b000v000p071-3p-oliver-graf-anon-11291759090-battery-sbh400-meter-direct-lan-2-summary.md)
