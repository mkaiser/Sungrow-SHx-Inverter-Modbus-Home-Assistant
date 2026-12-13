---
type: source
title: sh10rt-20-b001v000p023-3p-anonymous-anon-81973857567-battery-unknown-module.json
source_path: ../device-diagnosis/results/inverter/sh10rt-20-b001v000p023-3p-anonymous-anon-81973857567-battery-unknown-module.json
ingested: '2026-12-13'
created: '2026-12-13'
tags:
  - diagnosis
  - sh10rt-20
  - sapphire-h-b001-v000-p023
  - anonymous
  - winet
---

# SH10RT-20, P023, anonymous, through a WiNet-S, under an external EMS

A read-only diagnosis from Home Assistant, read 2026-12-12 at 09:38 UTC through a WiNet-S
(`WINET-SV200.001.00.P045`), signed anonymous. Source:
`device-diagnosis/results/inverter/sh10rt-20-b001v000p023-3p-anonymous-anon-81973857567-battery-unknown-module.json`.
Firmware `SAPPHIRE-H_B001.V000.P023` ([P023](../entities/firmware-sapphire-h-b001-v000-p023.md)); a 12.8 kWh
battery, its firmware unread; a recording of 1584 samples over 27 hours and 1712 plausibility observations.

- **Driven by an energy manager**: 13050 reads 3 and the running state 0x4000, *Running in External EMS mode*;
  the forced command reads 0xBB at 1390 W while the battery gives 1387 W. The EMS heartbeat reads 979.
- **Its own meter registers read 0**, the grid power, the phases and channel 2, and so does the load (13008): the
  grid meter is not on this inverter. The power balance therefore reads a median ratio of 0.000, which the
  plausibility check calls *could not tell*, and the meter checks found no observation over 300 W.
- What a WiNet-S always refuses was refused: 6100, the meter phases (5741, 5744), the history blocks and the
  sub-controller firmware ([WiNet-S](../entities/device-winet-s.md)). 13018 reads 0xFFFF.
- Battery voltage times current matched (0.995), the trackers (0.969) and the phases (0.985), and the daily PV
  counter against power (1.031).

## Against the code

The meter reading 0 is right for a meter that is not there. The load sensor reading 0 W on such a site is
not: the load is the energy manager's to measure. The integration now shows the load, the meter, the
grid power and the daily import and export as unavailable while 13050 reads 3 and the load, the meter
and the export all read 0 (`Derived.grid_unmeasured`, `UNMEASURED_UNDER_EMS`,
`tests/test_external_ems_grid.py`); taking them from the energy manager is T-186 (Load under external EMS).
