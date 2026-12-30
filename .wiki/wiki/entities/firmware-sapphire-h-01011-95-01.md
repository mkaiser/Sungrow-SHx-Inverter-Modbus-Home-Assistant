---
type: entity
title: SAPPHIRE-H_01011.95.01
tags: [firmware, sapphire-h-01011-95-01]
created: '2026-12-23'
---

# SAPPHIRE-H_01011.95.01

The oldest SH-RT version 1 read here, in the older numbering that
[01011.95.03](firmware-sapphire-h-01011-95-03.md) shares. Read on
[Oliver Schlecht](installation-oliver-schlecht.md)'s SH8.0RT (not a V112) over its own LAN port, read only
([the reading](../sources/sh80rt-3p-oliver-schlecht-anon-121076-battery-sbr096-meter-direct-lan-summary.md)),
and on an anonymous SH10RT-V112 through a WiNet-S on WLAN, with five capability-test runs
([the reading](../sources/sh10rt-v112-3p-anonymous-anon-927333-battery-sbr096-winet-wlan-summary.md)).

- **13250, 13265, 13280 and 13200 time out**, 3 of 3 rounds, while every other block answers: the four blocks 95.03
  fails, there by closing the connection, here and on [51.05](firmware-sapphire-h-01011-51-05.md) by silence. In
  `ABSENT_ON_FIRMWARE` (`src/sungrow_modbus/hybrid_inverter/capabilities.py`), so none of them is asked.
- 31211 and 13018 read 0xFFFF: no PV cut, no PV power limitation.
- **Watched on the SH10RT-V112**: the EMS heartbeat ended a charge 39 to 41 s after 40 s was written, a 2000 W
  site import limit held import at 1967 W, and the global MPP scan moved tracker 1 from 451 V to 274 V. All three are in
  `CONFIRMED_ON_FIRMWARE`. The discharge windows were not: nothing was discharging to stop.
- [Register 13074](register-13074.md)'s write scale is unmeasured here: no capability test.

## Diagnoses

- [SH8.0RT on 01011.95.01, Oliver Schlecht, the inverter's own LAN port](../sources/sh80rt-3p-oliver-schlecht-anon-121076-battery-sbr096-meter-direct-lan-summary.md)
- [SH10RT-V112 on 01011.95.01, anonymous, a WiNet-S on WLAN, five capability-test runs](../sources/sh10rt-v112-3p-anonymous-anon-927333-battery-sbr096-winet-wlan-summary.md)
