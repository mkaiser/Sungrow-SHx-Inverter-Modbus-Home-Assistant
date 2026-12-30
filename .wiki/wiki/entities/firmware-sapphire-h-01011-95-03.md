---
type: entity
title: SAPPHIRE-H_01011.95.03
tags: [firmware, sapphire-h-01011-95-03]
created: '2026-10-29'
updated: '2026-12-30'
---

# SAPPHIRE-H_01011.95.03

The older SH-RT numbering, which the diagnoses do not carry: the 13250 block does not read, so the
string is known from 2582 and from the export scale the integration stored with it. Seen on
[fwitten](installation-fwitten.md)'s SH10RT-V112 pair before their upgrade to
[P023](firmware-sapphire-h-b001-v000-p023.md), and on both SH10RT-20s of
[swo14](installation-swo14.md)'s cluster.

- [Register 13074](register-13074.md) stores a written word **as handed** (1:1), the only SH-RT
  firmware measured to do so, now at two installations and on two models: fwitten's SH10RT-V112
  and both of swo14's SH10RT-20s (the held 10000 W and 9580 W written back and accepted, with
  feed-in limitation lifted for the one write).
- [Register 31211](register-31211.md) answers the sentinel: no PV cut. 13017 does not answer
  either: no forced startup.
- **The 13250 block fails in two ways.** At fwitten it **closed the connection** -- which is why
  `ABSENT_ON_FIRMWARE` gates `FIRMWARE_VERSIONS` and `METER_CHANNEL_2` off here, to stop the
  reconnect cost -- and at swo14, behind a Modbus proxy, it is **refused with an exception**. The
  gate is right either way, and a proxy may be what turns one into the other. The same four
  blocks **time out** on [95.01](firmware-sapphire-h-01011-95-01.md) and
  [51.05](firmware-sapphire-h-01011-51-05.md), one direct reading each, and on
  [71.21](firmware-sapphire-h-01011-71-21.md), one reading through a proxy.
- **[Register 13023](register-13023.md) reads 0 on a slave with no battery here**, where
  fwitten's slave on P023 answered 0xFFFF. The firmware decides which, not the role.
- **13022 is a signed word here**, 62365 for -3171 W ([swo14](../sources/sh10rt-20-3p-swo14-anon-005410-battery-thirdparty-meter-direct-lan-4-summary.md)), where the B001, SH-RS and
  SH-T readings hold a magnitude ([the query](../queries/is-battery-power-firmware-dependent.md)).
- **Forced discharge and the discharge windows work**: 1251 W for 1250 W
  ([swo14](../sources/sh10rt-20-3p-swo14-anon-005410-battery-thirdparty-meter-direct-lan-3-summary.md)), and 1726, 0, 1758.5 W ([swo14](../sources/sh10rt-20-3p-swo14-anon-005410-battery-thirdparty-meter-direct-lan-4-summary.md)). 13059 refuses 51 %.
- **Five controls watched on an SH8.0RT-V112 over its LAN port** ([Rittek](../sources/sh80rt-v112-3p-rittek-anon-763725-battery-sbr096-meter-direct-lan-summary.md)): the EMS heartbeat (a 1249 W
  charge ended 43 to 45 s after 40 s), the site import limit (a 1810 W cap, import from 2426 W to 1786.5 W), the
  forced-charging window (1999 W, the first version 1 firmware to take it), the discharge windows (1794.5, 0,
  1184 W) and the inverter's clock (59.5 s of 60 s). Each is in `CONFIRMED_ON_FIRMWARE`, the discharge windows on
  swo14's reading and this one. The four firmware blocks timed out there.
- **A restart after dark waited in Standby** for 900 s at the 20 % floor with backup mode on: outcome 5, every
  setting restored ([Rittek](../sources/sh80rt-v112-3p-rittek-anon-763725-battery-sbr096-meter-direct-lan-summary.md)).

## Diagnoses

- [SH10RT-V112, pre-B001 firmware, fwitten slave, the inverter's own LAN port](../sources/sh10rt-v112-3p-fwitten-anon-334424-battery-none-direct-lan-summary.md)
- [SH10RT-V112, pre-B001 firmware, fwitten slave, a WiNet-S (medium not reported)](../sources/sh10rt-v112-3p-fwitten-anon-334424-battery-none-winet-summary.md)
- [SH10RT-V112, pre-B001 firmware, fwitten master, the inverter's own LAN port](../sources/sh10rt-v112-3p-fwitten-anon-864931-battery-sbr096-meter-direct-lan-summary.md)
- [SH10RT-V112, pre-B001 firmware, fwitten master, a WiNet-S (medium not reported)](../sources/sh10rt-v112-3p-fwitten-anon-864931-battery-sbr096-winet-summary.md)
- [SH10RT-20 on 01011.95.03, swo14's host inverter, a BYD pack, through a Modbus proxy](../sources/sh10rt-20-3p-swo14-anon-005410-battery-thirdparty-meter-direct-lan-summary.md)
- [SH10RT-20 on 01011.95.03, swo14's host inverter, 53 minutes later](../sources/sh10rt-20-3p-swo14-anon-005410-battery-thirdparty-meter-direct-lan-2-summary.md)
- [SH10RT-20 on 01011.95.03, swo14's slave inverter, no battery of its own](../sources/sh10rt-20-3p-sw14-anon-256171-battery-none-direct-lan-summary.md)
- [SH10RT-20 on 01011.95.03, swo14's host, battery full, no car charging](../sources/sh10rt-20-3p-swo14-anon-005410-battery-thirdparty-meter-direct-lan-3-summary.md)
- [SH10RT-20 on 01011.95.03, swo14's host, the car charging](../sources/sh10rt-20-3p-swo14-anon-005410-battery-thirdparty-meter-direct-lan-4-summary.md)
- [SH10RT-20 on 01011.95.03, swo14's slave, no car charging](../sources/sh10rt-20-3p-swo14-anon-256171-battery-none-direct-lan-summary.md)
- [SH10RT-20 on 01011.95.03, swo14's slave, the car charging, outcome 5](../sources/sh10rt-20-3p-swo14-anon-256171-battery-none-direct-lan-2-summary.md)
- [SH8.0RT-V112 on 01011.95.03, Rittek, its own LAN port, five controls watched](../sources/sh80rt-v112-3p-rittek-anon-763725-battery-sbr096-meter-direct-lan-summary.md)
