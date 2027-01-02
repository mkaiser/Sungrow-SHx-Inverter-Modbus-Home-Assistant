---
type: source
title: sh25t-b000v000p071-3p-adam-grieger-anon-542140-battery-sungrow-winet-lan-3.json
source_path: ../device-diagnosis/results/inverter/sh25t-b000v000p071-3p-adam-grieger-anon-542140-battery-sungrow-winet-lan-3.json
ingested: '2027-01-02'
created: '2027-01-02'
tags:
  - diagnosis
  - sh25t
  - pearl-h-b000-v000-p071
  - adam-grieger
  - winet
  - energybridge
  - capability-test
---

# SH25T on P071, Adam Grieger, the third reading: both stacks as devices, and the clock through a WiNet-S2

Home Assistant's diagnosis on 1.2.0b2, read 2027-01-02 at 00:08 UTC (schema 37), with an extended test at 00:22 UTC,
the inverter clock test enabled. Posted to #839 with the owner's notes (`.wiki/raw/github-786-839-844-2027-01-02.md`). Source:
`device-diagnosis/results/inverter/sh25t-b000v000p071-3p-adam-grieger-anon-542140-battery-sungrow-winet-lan-3.json`.
[The first reading](sh25t-b000v000p071-3p-adam-grieger-anon-542140-battery-sungrow-winet-lan-summary.md),
[the second](sh25t-b000v000p071-3p-adam-grieger-anon-542140-battery-sungrow-winet-lan-2-summary.md); the machine and
its firmware are theirs.

| | |
| --- | --- |
| Installation | [Adam Grieger](../entities/installation-adam-grieger.md) |
| Model | [SH25T](../entities/device-sh-t.md), type code `0x0E28` |
| Inverter firmware | [`PEARL-H_B000.V000.P071`](../entities/firmware-pearl-h-b000-v000-p071.md), version 1 `PEARL-H_01011.01.45` |
| Communication module | `WINET-SV300.001.03.P032`, a WiNet-S2 |
| Battery | two [SBR192](../entities/device-sbr-battery.md), 5639 38.4 kWh, 84.6 % |
| Meter | the [EnergyBridge](../entities/device-energybridge.md) EB80T at unit 4 |

## The stacks and the EnergyBridge

- **Both stacks read, each at a unit of its own**: unit 2 at 82.2 % and 406.4 V, −10.8 A, health 96 %; unit 3
  (`battery_pack.further_packs`) at 87.0 %, 406.6 V, −11.9 A, health 98 %. Neither shows a cell value or a fitted
  module through the dongle. The WiNet-S2's mDNS record names them `battery1` (unit 2) and `battery2` (unit 3), both
  SBR192.
- **The BMS limits read 30 A each way** (`bms_max_charging_current`, `bms_max_discharging_current`), and the
  inverter's own limits 12500 and 12300 W (33047, 33048), for the two stacks together. By the owner, and by Sungrow
  Australia's chart (`.wiki/raw/sungrow-au-sbr-sbh-cross-reference-chart-v2-2.md`), stacks in parallel add capacity
  and not current. The capability test took 19440 W as its battery ceiling, T-346 (Parallel stacks power limit)'s
  linear rule, which this contradicts; the integration now takes the BMS's figure for parallel stacks instead.
- **The EB80T answers at unit 4** (the `meter` section, stand-in `anon-182110`), phase voltages about 241 V.

## The capability test

Outcome 3, everything restored: twelve fields written back through the WiNet-S2, 34 left as they were.

- **The inverter clock: moved 59 s of the 60 s commanded and ran on for 12 s from there**, the first clock test
  through a WiNet-S2; a dongle's stale copy cannot run on, so the read-back counts. So P071 is in
  `CONFIRMED_ON_FIRMWARE` for `CLOCK_CONTROL` (`src/sungrow_modbus/hybrid_inverter/capabilities.py`).
- Forced charge and discharge at 1250 W (1244 W and 1250 W during), the charge ceiling, the export limit under a
  discharge, the PV cut, the global MPP scan, the EMS modes 2, 3 and 4, backup mode, load control and the weekend
  discharge enable's write paths: as told. A restart: stopped after 2 s, running after 149 s.
- Could not tell: the forced-charging window (33209 refused its own word by 0x06 and 0x10, as on every SH-T firmware
  measured), and the upper bounds of five settings, refused with 0x04 through the dongle.
- 13074's write scale not determined at the held 15000 W; a read of 2026-12-29 found "stores a written word as handed".

## The read comparison

487 holding words compared, all reached: eight differ, each a block's word against a lone 0 (31216: 85 and 0; 31227,
33541-33543, 33545, 33546, 33548: 0xFFFF and 0), and 5005 moved. As at gerd and bar12
([WiNet-S](../entities/device-winet-s.md)).
