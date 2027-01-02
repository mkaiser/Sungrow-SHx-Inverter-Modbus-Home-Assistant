---
type: entity
title: SAPPHIRE-H_01011.51.04
tags: [firmware, sapphire-h-01011-51-04]
created: '2026-12-27'
---

# SAPPHIRE-H_01011.51.04

An SH-RT version 1 of the `51.0x` series, version 2 `SAPPHIRE-H_03011.51.03`, the one before
[51.05](firmware-sapphire-h-01011-51-05.md). Read once, on [JP](installation-jp.md)'s SH10RT-V112 over its own LAN port
behind a Modbus proxy, with a capability test ([the reading](../sources/sh10rt-v112-3p-jp-anon-035020-battery-sbr128-meter-winet-lan-summary.md)).

- **13250, 13265, 13280 and 13200 time out**, 3 of 3 rounds, every other block answering, as on 51.05. In
  `ABSENT_ON_FIRMWARE` (`src/sungrow_modbus/hybrid_inverter/capabilities.py`), so no poll and no probe asks for them
  ([firmware gating](../concepts/firmware-gating.md)).
- **Four controls watched**, all in `CONFIRMED_ON_FIRMWARE`: the [EMS heartbeat](register-13080.md) ended a charge 39 to
  41 s after 40 was written; the [site import limit](register-32998.md) took import from 2279 W to 1604 W under a
  1650 W cap; a forced-charging window charged 7295 W ([33208](register-33209.md) takes its own word here); the
  discharge windows moved away stopped a 1754.5 W discharge.
- **[Register 13074](register-13074.md) stores a written word as handed**: the held 10000 accepted written back, 600
  read back 600, over the cable.
- 33047, 33048, 13052, 33149 and 33150 store a value over the maximum the integration offers; 13058 and 13059 refuse
  one.
- **[The clock](register-5000-to-5005.md) can be set and the global MPP scan works** ([the second reading](../sources/sh10rt-v112-3p-jp-anon-035020-battery-sbr128-meter-winet-lan-2-summary.md), in
  daylight): 59.5 s of 60 s, running on 12 s; tracker 2 from 423 V to 312 V. Both in `CONFIRMED_ON_FIRMWARE` by
  version 1, since 13250 never answers here.
- A restart took 377 s from the start command to Running.
- 31211 and 13018 read 0xFFFF: no PV cut, no PV power limitation. 13088 does not read.

## Diagnoses

- [SH10RT-V112 on 01011.51.04, JP, the inverter's own LAN port behind a proxy](../sources/sh10rt-v112-3p-jp-anon-035020-battery-sbr128-meter-winet-lan-summary.md)
- [The second reading, in daylight](../sources/sh10rt-v112-3p-jp-anon-035020-battery-sbr128-meter-winet-lan-2-summary.md)
