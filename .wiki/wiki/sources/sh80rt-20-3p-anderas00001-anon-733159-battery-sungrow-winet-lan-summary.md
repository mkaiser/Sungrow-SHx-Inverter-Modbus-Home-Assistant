---
type: source
title: sh80rt-20-3p-anderas00001-anon-733159-battery-sungrow-winet-lan.json
source_path: ../device-diagnosis/results/inverter/sh80rt-20-3p-anderas00001-anon-733159-battery-sungrow-winet-lan.json
ingested: '2027-01-02'
created: '2027-01-02'
tags:
  - diagnosis
  - sh80rt-20
  - sapphire-h-b001-v000-p023
  - winet-s
  - capability-test
---

# SH8.0RT-20 on 01011.95.14, Anderas00001, through a WiNet-S: battery checks without a battery power

Home Assistant's diagnosis on 1.2.0b2 (schema 37), read 2027-01-02 at 13:08 UTC, with six extended runs between 11:02
and 13:12 UTC, the battery at 3 %. Posted as #846 ("Set the Clock - Global MPP Scan"); the reporter is `Anderas00001`.
Source: `device-diagnosis/results/inverter/sh80rt-20-3p-anderas00001-anon-733159-battery-sungrow-winet-lan.json`. The
same inverter, stand-in `anon-733159`, as [the reading of 2027-01-01](sh80rt-20-3p-anonymous-anon-733159-battery-sungrow-direct-lan-summary.md)
and [its second](sh80rt-20-3p-anonymous-anon-733159-battery-sungrow-direct-lan-2-summary.md).

| | |
| --- | --- |
| Model | [SH8.0RT-20](../entities/device-sh-rt.md), type code `0x0E12` |
| Firmware | version 1 `SAPPHIRE-H_01011.95.14`, version 2 `SAPPHIRE-H_03011.95.14`; 13250 refused, so read as [P023](../entities/firmware-sapphire-h-b001-v000-p023.md) |
| Battery | an [SBR096](../entities/device-sbr-battery.md) by the owner; 2.9 % on the inverter, 196.3 V |
| Transport | a [WiNet-S](../entities/device-winet-s.md); iSolarCloud polls too |
| Capability test | six runs, outcome 3 each, nothing left changed |

## What is new

- **Every battery check said "nothing answered before the write"**, in every run: forced charge, the forced-charging
  window, the EMS heartbeat. This dongle refuses 5214 (`battery_power` reads None), and the capability test's sample
  reads that register alone (`_sample`, `src/sungrow_modbus/capability_test/base.py`), while 13022 (0 W) and 13001 (0)
  answered in the same refresh. The integration's own battery power falls back to them
  (`Derived._battery_discharge_w`, `src/sungrow_modbus/hybrid_inverter/derived.py`); the test does not: T-391 (Sample
  battery fallback).
- **The clock** moved 59 s and ran on for 12 s, as in the second reading; 95.14 is P023 here, which has it.
- **The global MPP scan works through this WiNet-S**: tracker 1 went from 483 V to 296 V after 0xAA (run 2). The first
  run saw no tracker leave its range within 10 s, which through a dongle may be a stale copy.
- **The PV generation cut** (run 6) could not tell: the input drifted.
- The export limit was not written: 13074's write scale is not known on 95.14
  (`WRITE_SCALE_ON_FIRMWARE`, `src/sungrow_modbus/hybrid_inverter/export_scale.py`).

## What repeats

- 13036, the daily import, stood at 8 kWh while its total rose 1.0 kWh: T-229 (Stuck daily counters).
- The upper bounds could not tell through the dongle; EMS modes 2, 3 and 4 were taken.
