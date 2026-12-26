---
type: entity
title: SAPPHIRE-H_01011.71.21
tags: [firmware, sapphire-h-01011-71-21]
created: '2026-12-25'
---

# SAPPHIRE-H_01011.71.21

An SH-RT version 1, version 2 `SAPPHIRE-H_03011.71.18`. Read once, on [TheSimpleZ](installation-thesimplez.md)'s SH10RT-V112 over
its own LAN port through a Modbus proxy, read only ([the reading](../sources/sh10rt-v112-3p-thesimplez-anon-55803554530-battery-sbr128-meter-direct-lan-summary.md)).

- **13250, 13265, 13280 and 13200 never answer**, 3 of 3 rounds: the blocks [95.03](firmware-sapphire-h-01011-95-03.md),
  [95.01](firmware-sapphire-h-01011-95-01.md) and [51.05](firmware-sapphire-h-01011-51-05.md) fail. In `ABSENT_ON_FIRMWARE`
  (`src/sungrow_modbus/hybrid_inverter/capabilities.py`), so none of them is asked.
- 31211 and 13018 read 0xFFFF: no PV cut, no PV power limitation.
- [Register 13074](register-13074.md)'s write scale is unmeasured in a diagnosis here.

## Diagnoses

- [SH10RT-V112 on 01011.71.21, TheSimpleZ, the inverter's own LAN port through a proxy](../sources/sh10rt-v112-3p-thesimplez-anon-55803554530-battery-sbr128-meter-direct-lan-summary.md)
