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
- **The extended test in sunshine** ([third reading](../sources/sh25t-b000v000p071-3p-oliver-graf-anon-11291759090-battery-sbh400-meter-rs485-summary.md)), battery at 60 %, 9.7 kW of export: the forced charge and
  discharge followed at once, export fell to 1253 W under a 1250 W cap (not judged, PV moved), the feed-in ratio
  (13088) took a write and 13074 followed, and a global MPP scan swept tracker 2. With a recording of two and a half days.
- The power balance check reads 0.79 here: the large loads are not on the backup output, and a heating rod draws beside it.
- Still to measure here: the export limit on a steady day, the import limit and the EMS heartbeat (after dark, the
  battery not charging), and a forced charge from a discharging battery.

## Diagnoses

- [SH25T, B000.V000.P071, Oliver Graf, over RS485](../sources/sh25t-b000v000p071-3p-oliver-graf-anon-11291759090-battery-sbh400-meter-direct-lan-summary.md)
- [SH25T, B000.V000.P071, Oliver Graf, over RS485, second reading: the extended test](../sources/sh25t-b000v000p071-3p-oliver-graf-anon-11291759090-battery-sbh400-meter-direct-lan-2-summary.md)
- [SH25T, B000.V000.P071, Oliver Graf, over RS485, third reading: the extended test in sunshine, with a recording](../sources/sh25t-b000v000p071-3p-oliver-graf-anon-11291759090-battery-sbh400-meter-rs485-summary.md)
