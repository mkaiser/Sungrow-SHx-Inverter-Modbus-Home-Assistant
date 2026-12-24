---
type: entity
title: PEARL-H_B000.V000.P069
created: '2026-12-24'
tags:
  - firmware
  - pearl-h-b000-v000-p069
---

# PEARL-H_B000.V000.P069

[SH-T](device-sh-t.md) firmware, version 1 `PEARL-H_01011.01.43`, read once, on [jusmop](installation-jusmop.md)'s SH15T
through a [WiNet-S](device-winet-s.md) `P032`
([the diagnosis](../sources/sh15t-b000v000p069-3p-jusmop-anon-40178079973-battery-sbr224-winet-wlan-summary.md)).

- **The PV cut works**: [31211](register-31211.md) answers 0x55, and 0xAA took PV from 7580 W to 30 W; in
  `CONFIRMED_ON_FIRMWARE` (`src/sungrow_modbus/hybrid_inverter/capabilities.py`).
- **[13074](register-13074.md) stores a written word as handed**, as every SH-T measured; in `WRITE_SCALE_ON_FIRMWARE`
  (`src/sungrow_modbus/hybrid_inverter/export_scale.py`).
- **[33209](register-33209.md) refuses even its own word**, as on P067 and P071, so the charge window cannot be written.
- **Daily import (13036) and daily export (13045) stood at 0** while their totals rose, through the dongle; whether the
  firmware or the WiNet-S `P032` is the cause is not measured.

## Diagnoses

- [SH15T, B000.V000.P069, jusmop, an SBR224 through a WiNet-S](../sources/sh15t-b000v000p069-3p-jusmop-anon-40178079973-battery-sbr224-winet-wlan-summary.md)
