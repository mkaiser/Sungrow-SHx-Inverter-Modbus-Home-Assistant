---
type: entity
title: SAPPHIRE-H_01011.95.01
tags: [firmware, sapphire-h-01011-95-01]
created: '2026-12-23'
---

# SAPPHIRE-H_01011.95.01

The oldest SH-RT version 1 read here, in the older numbering that
[01011.95.03](firmware-sapphire-h-01011-95-03.md) shares. Read once, on
[Oliver Schlecht](installation-oliver-schlecht.md)'s SH8.0RT (not a V112) over its own LAN port, read only
([the reading](../sources/sh80rt-3p-oliver-schlecht-anon-12107613165-battery-sbr096-meter-direct-lan-summary.md)).

- **13250, 13265, 13280 and 13200 time out**, 3 of 3 rounds, while every other block answers: the four blocks 95.03
  fails, there by closing the connection, here and on [51.05](firmware-sapphire-h-01011-51-05.md) by silence. In
  `ABSENT_ON_FIRMWARE` (`src/sungrow_modbus/hybrid_inverter/capabilities.py`), so none of them is asked.
- 31211 and 13018 read 0xFFFF: no PV cut, no PV power limitation.
- [Register 13074](register-13074.md)'s write scale is unmeasured here: no capability test.

## Diagnoses

- [SH8.0RT on 01011.95.01, Oliver Schlecht, the inverter's own LAN port](../sources/sh80rt-3p-oliver-schlecht-anon-12107613165-battery-sbr096-meter-direct-lan-summary.md)
