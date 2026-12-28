---
type: entity
title: PEARL-H_B000.V000.P069
created: '2026-12-24'
tags:
  - firmware
  - pearl-h-b000-v000-p069
---

# PEARL-H_B000.V000.P069

[SH-T](device-sh-t.md) firmware, version 1 `PEARL-H_01011.01.43`, read on two SH15Ts, each through a [WiNet-S](device-winet-s.md) `P032`: [jusmop](installation-jusmop.md)'s
([the diagnosis](../sources/sh15t-b000v000p069-3p-jusmop-anon-40178079973-battery-sbr224-winet-wlan-summary.md)) and an
anonymous one, read only ([the download](../sources/sh15t-b000v000p069-3p-anonymous-anon-82050831012-battery-sbh150-winet-lan-summary.md)).

- **The PV cut works**: [31211](register-31211.md) answers 0x55, and 0xAA took PV from 7580 W to 30 W; in
  `CONFIRMED_ON_FIRMWARE` (`src/sungrow_modbus/hybrid_inverter/capabilities.py`).
- **[13074](register-13074.md) stores a written word as handed**, as every SH-T measured; in `WRITE_SCALE_ON_FIRMWARE`
  (`src/sungrow_modbus/hybrid_inverter/export_scale.py`).
- **[33209](register-33209.md) refuses even its own word**, as on P067 and P071, so the charge window cannot be written.
- **Daily import (13036) and daily export (13045) stood at 0** while their totals rose at jusmop's, through the dongle.
- **A write of 99 % to 13088 was taken** and 13074 followed, 15000 W to 14850 W, through the dongle
  ([the second reading](../sources/sh15t-b000v000p069-3p-jusmop-anon-40178079973-battery-sbr224-winet-wlan-2-summary.md)).
  **On the second SH15T they count** (38.6 kWh and 0.1 kWh), on the same firmware behind the same WiNet-S `P032`
  ([the download](../sources/sh15t-b000v000p069-3p-anonymous-anon-82050831012-battery-sbh150-winet-lan-summary.md)), so neither the firmware nor that dongle version leaves them at 0 by itself.

## Diagnoses

- [SH15T, B000.V000.P069, jusmop, an SBR224 through a WiNet-S](../sources/sh15t-b000v000p069-3p-jusmop-anon-40178079973-battery-sbr224-winet-wlan-summary.md)
- [SH15T, B000.V000.P069, anonymous, an SBH150 through a WiNet-S, after dark](../sources/sh15t-b000v000p069-3p-anonymous-anon-82050831012-battery-sbh150-winet-lan-summary.md)
- [SH15T, B000.V000.P069, jusmop, second reading: the feed-in ratio written](../sources/sh15t-b000v000p069-3p-jusmop-anon-40178079973-battery-sbr224-winet-wlan-2-summary.md)
