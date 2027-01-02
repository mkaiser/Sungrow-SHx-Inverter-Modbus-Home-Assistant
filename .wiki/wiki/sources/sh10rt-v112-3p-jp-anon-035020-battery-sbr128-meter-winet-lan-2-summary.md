---
type: source
title: sh10rt-v112-3p-jp-anon-035020-battery-sbr128-meter-winet-lan-2.json
source_path: ../device-diagnosis/results/inverter/sh10rt-v112-3p-jp-anon-035020-battery-sbr128-meter-winet-lan-2.json
ingested: '2027-01-02'
created: '2027-01-02'
tags:
  - diagnosis
  - sh10rt-v112
  - sapphire-h-01011-51-04
  - proxy
  - sbr128
  - capability-test
---

# SH10RT-V112 on 01011.51.04, JP, second reading: the clock and the MPP scan in daylight

The same house as [the first reading](sh10rt-v112-3p-jp-anon-035020-battery-sbr128-meter-winet-lan-summary.md), read
2027-01-02 at 13:01 UTC by Home Assistant's diagnosis on 1.1.0 (schema 35), followed by an extended test at 13:14 UTC
in daylight, the battery at 98 %. Posted as #847; the reporter is `JP`. Source:
`device-diagnosis/results/inverter/sh10rt-v112-3p-jp-anon-035020-battery-sbr128-meter-winet-lan-2.json`.

| | |
| --- | --- |
| Model | [SH10RT-V112](../entities/device-sh-rt.md), type code `0x0E0F` |
| Stand-in serial | `anon-035020` |
| Firmware | version 1 [`SAPPHIRE-H_01011.51.04`](../entities/firmware-sapphire-h-01011-51-04.md), unchanged; 13250 does not answer |
| Transport | the Modbus proxy shared with evcc; the document's verdict: the inverter's own LAN port (owner: `winet_lan`) |
| Capability test | one run, outcome 3, every setting already holding its original value at the restore |

## The capability test

Over the cable, so the readbacks count.

- **[The clock](../entities/register-5000-to-5005.md) can be set**: it moved 59.5 s of 60 s and ran on for 12 s from
  there. Now in `CLOCK_CONTROL`, keyed by version 1 (`src/sungrow_modbus/hybrid_inverter/capabilities.py`).
- **The global MPP scan works**: tracker 2 went from 423 V to 312 V after 0xAA. Now in `GLOBAL_MPP_SCAN_CONTROL`.
- **Forced discharge**: 1250 W commanded, 1246 W measured, from idle, and back to 0.
- **The forced-charging window** opened around now charged the battery at 3938 W (before 0, after -1404 W); already
  confirmed on 51.04 by the first reading.
- **The discharging start threshold** (33150) raised to 1000 W stopped a 321 W discharge, which came back at 357 W.
- **The forced-charging window 2 encoding**: six registers read back the word written, schedule off.
- **The export limit under a discharge** and **the discharge windows away from now** could not tell: the house moved
  across the measurement. 13074 stores a written word as handed, as `WRITE_SCALE_ON_FIRMWARE` already has it for 51.04
  (`src/sungrow_modbus/hybrid_inverter/export_scale.py`).
- **Upper bounds**: 13058 refused 51 % and 13057 101 %; the charge, discharge and forced powers took and stored 8600 W
  above their 8500 W maximum, and the two start thresholds 1010 W above 1000 W, so those bounds are not enforced.
- The EMS mode options 2, 3 and 4 were all taken.

## The readings

Every plausibility check matched, over 240 observations: the power balance (0.936), the battery's and trackers'
voltage times current, the meter's phases, the daily counters against power and against their totals, and a midnight
reset. Running states: Standby 261, Starting 1, Running 1717, forced mode 237.
