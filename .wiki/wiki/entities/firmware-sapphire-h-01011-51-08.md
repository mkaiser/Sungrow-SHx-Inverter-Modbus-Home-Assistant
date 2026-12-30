---
type: entity
title: SAPPHIRE-H_01011.51.08
tags: [firmware, sapphire-h-01011-51-08]
created: '2026-12-30'
---

# SAPPHIRE-H_01011.51.08

An SH-RT version 1 in the numbering of [51.04](firmware-sapphire-h-01011-51-04.md) and
[51.05](firmware-sapphire-h-01011-51-05.md), version 2 `SAPPHIRE-H_03011.51.07`. Read on
[Stefan](installation-stefan.md)'s two SH6.0RT-V112, read only.

- **13200 and 13250-13280 drop the connection**, 3 of 3 rounds on both machines, while every other block answers. In
  `ABSENT_ON_FIRMWARE` (`src/sungrow_modbus/hybrid_inverter/capabilities.py`), so none of them is asked.
- No capability test: nothing is confirmed on it.

## Diagnoses

- [The host](../sources/sh60rt-v112-3p-stefan-anon-722345-battery-sbr128-meter-direct-lan-summary.md)
- [The client](../sources/sh60rt-v112-3p-wr2-anon-616712-battery-none-direct-lan-summary.md)
