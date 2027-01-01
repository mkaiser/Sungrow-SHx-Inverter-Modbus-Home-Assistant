---
type: entity
title: PEARL-H_01011.01.31
tags: [firmware, pearl-h-01011-01-31]
created: '2026-12-28'
---

# PEARL-H_01011.01.31

An SH-T version 1, version 2 `PEARL-H_03011.01.31`, one after [01.30](firmware-pearl-h-01011-01-30.md). Read once, on
[brucesm](installation-brucesm.md)'s [SH15T](device-sh-t.md) through a WiNet-S, as a diagnostics download with 37
capability-test runs and no register dump ([the reading](../sources/sh15t-3p-brucesm-anon-307672-battery-sbh400-winet-wlan-summary.md)).

- **13250 was refused** through the dongle, so its `B000.V000.P0xx` name is not read: 2582 alone identifies it, as on
  01.30. Whether the block is refused or silent on the inverter's own port is unread.
- **Watched: the [heartbeat](register-13080.md) and the [global MPP scan](register-30230.md)**, both in
  `CONFIRMED_ON_FIRMWARE` under this version-1 string (`src/sungrow_modbus/hybrid_inverter/capabilities.py`); forced
  charge and discharge, the export limit under a discharge and a restart.
- **The [site import limit](register-32998.md) capped more than asked**, three times, so it is not confirmed here,
  where 01.30 has it.
- **[Register 13074](register-13074.md) stores a written word as handed**: the held 15000 W written back was accepted,
  where ten times it is above the maximum, so it is in `export_scale.WRITE_SCALE_ON_FIRMWARE`.
- One [PV cut](register-31211.md) at 734 W of PV did nothing; 13018 reads 0xFFFF.
- 33209 refused its own word 1 and 33155 a write, each with 0x04.

## Diagnoses

- [SH15T on PEARL-H 01011.01.31, brucesm, an SBH400 through a WiNet-S](../sources/sh15t-3p-brucesm-anon-307672-battery-sbh400-winet-wlan-summary.md)
