---
type: entity
title: SH-K hybrid inverters
tags: [inverter, sh-k, single-phase]
created: '2026-12-28'
---

# SH-K hybrid inverters

The K family (`Family.K`, `src/sungrow_modbus/hybrid_inverter/capabilities.py`): the SH5K-V13, SH3K6, SH4K6, SH5K-20,
SH3K6-30, SH4K6-30 and SH5K-30 (`DEVICE_TYPES`, `src/sungrow_modbus/const.py`). One has been read, an SH5K-30
(type code `0x0D0C`) over its own LAN port ([ScotchlineHome](installation-scotchlinehome.md),
[the diagnosis](../sources/sh5k-30-1p-scotchlinehome-anon-36058321967-battery-unknown-direct-lan-summary.md)).

## What is established

On that one machine, read-only:

- **Version 1 (2582) is `LCD_SH5K-30_V01_V01_U`** and version 2 `MDSP_SH5K-30_V01_V01_R`: no `SAPPHIRE`, `PEARL` or
  `SUNSTONE` series.
- **6100 answers** on the LAN port, so the transport reads as direct ([transport detection](../concepts/transport-detection.md)).
- **5720 for 27, 13200, 13250, 13265 and 13280 time out** rather than refuse, 3 of 3 rounds.
- **Through the integration half the readings are missing**: the silent 5720 block empties the fast input component,
  the trackers, the phase and battery voltage with it, and without battery voltage no battery is granted. T-321 (K
  family silent block).
- **The battery reads through 13023 to 13025** (level, health, temperature) and the probe of 13020; 5083, 5084 and
  5639 read 0xFFFF, and so do 33047, 33048, 5628, 5635, 5636, 13087 and 31213, which the integration decodes as values.
- **13050 to 13052 answer** (EMS mode 0, command 0xCC, 1000 W). No write to a K has been watched.
- The energy counters behave: daily against total matched, and the daily counters reset at midnight.

## Diagnoses

- [SH5K-30, ScotchlineHome, over the inverter's LAN port](../sources/sh5k-30-1p-scotchlinehome-anon-36058321967-battery-unknown-direct-lan-summary.md)
