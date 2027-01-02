---
type: source
title: sh5k-30-1p-scotchlinehome-anon-360583-battery-unknown-direct-lan-3.json
source_path: ../device-diagnosis/results/inverter/sh5k-30-1p-scotchlinehome-anon-360583-battery-unknown-direct-lan-3.json
ingested: '2027-01-02'
created: '2027-01-02'
tags:
  - diagnosis
  - sh5k-30
  - sh-k
  - scotchlinehome
  - direct-lan
---

# SH5K-30, ScotchlineHome, on 1.2.0b3: the battery granted, and readings that are all ones

The diagnosis section of a Home Assistant diagnostics download on 1.2.0b3, read 2027-01-02 at 05:24 UTC (schema 37):
the readings only, no register dump, block read test or capability test. Committed as that section, unchanged, under
`document_label.label_for`. Posted to #844 with the owner's account of a forced discharge
(`.wiki/raw/github-786-839-844-2027-01-02.md`). Source:
`device-diagnosis/results/inverter/sh5k-30-1p-scotchlinehome-anon-360583-battery-unknown-direct-lan-3.json`. The
machine, the battery and the second PV inverter are those of
[the first reading](sh5k-30-1p-scotchlinehome-anon-360583-battery-unknown-direct-lan-summary.md) and
[the second](sh5k-30-1p-scotchlinehome-anon-360583-battery-unknown-direct-lan-2-summary.md). The `user_inputs.comment`
is the one of the first reading, and no longer holds: by the owner, forced charge and discharge now work.

## What 1.0.13b1's fix gives this machine

- **The battery is granted** and the fast input component reads: battery voltage 57.5 V, 99 %, the trackers 296.6 V
  and 375.7 V, the phase 241 V. Only 5720 to 5746 (`backup_and_meter_phases`) and the firmware blocks stay silent, as
  expected (T-321 (K family silent block)).

## Readings that are all ones

| Register | Field | Reads | Decoded |
| --- | --- | --- | --- |
| 5214-5215 | `battery_power` | 0xFFFFFFFF | −1 W |
| 5242 | `grid_frequency` | 0xFFFF | 655.35 Hz |
| 5601-5608 | `meter_active_power` and its phases | all ones | −1 W |
| 5631 | `battery_current` | 0xFFFF | −0.1 A |

At the same moment 13022 reads 41 W and 13001 says PV, charging and load (0x0B): the battery was charging about 40 W.
The earlier readings' dumps hold 0xFFFF at 5601-5604 and 5631 too, with 4411 W of load in the first, and
`battery_power` read −1 in all three readings of this machine and in the other SH5K-30's. So these are absence in the
K's own word, not readings. On 1.2.0b3 they were decoded as values, because −1 W is a reading on other models
(`ALL_ONES`, `src/sungrow_modbus/hybrid_inverter/capabilities.py`) and 5242 declared no sentinel. What followed:

- *Battery power* shows −1 W, and the charging and discharging powers 1 and 0 W: the owner's "0–1 W". The fallback to
  13022 signed by 13001 (`Derived._battery_discharge_w`) runs only where 5214 gives no value.
- `meter_direct` is granted on −1 W, and the grid's power reads −1 W.
- The grid frequency reads 655.35 Hz.

Since T-388 (K family all-ones readings) the K family's all ones at these fields are no value (`ALL_ONES_ON_K`), and
0xFFFF at 5242 is no value on every model.

## The battery

- 5639 reads 0xFFFF, no value, as on every K read: the capacity is not reported for this third-party battery.
- 13023 reads 99 %, the limits 10 and 100 %, the backup reserve 10 %; 13051 0xCC (stop) with 3000 W in 13052.
- The owner's forced discharge on 1 January (100 % to 15 % at about 10 points an hour, then 0 %, 9.9 kWh counted) is
  not in this file: the daily counters are of 2 January. The level and the counters are the inverter's own, from the
  battery's BMS; the integration decodes them.

## Other words

- The inverter alarm (input 13050) reads 0x4000, bit 14: "The energy meter input and output ports are reversed, or the
  meter is connected to other wrong terminals" by V1.1.11's Appendix 4 (`faults.py`). Whether that table holds for a
  K is not known.
- The counters behave: totals 27762.1 kWh PV, 17745.1 kWh discharged, 19668.1 kWh charged.
