---
type: entity
title: SAPPHIRE-H_B001.V000.P022
tags: [firmware, sapphire-h-b001-v000-p022]
created: '2026-10-29'
---

# SAPPHIRE-H_B001.V000.P022

SH-RT firmware in the B001 numbering ([SH-RT](device-sh-rt.md)).

- [Register 13074](register-13074.md) writes **times ten** (probed at [gerd](installation-gerd.md), cable and dongle).
- [Register 31211](register-31211.md) answers 0x55, and the cut is **confirmed** by a capability test at [gerd](installation-gerd.md) over the cable (2938 W, 0 W, 1913 W), so P022 is in `CONFIRMED_ON_FIRMWARE`.
- The cut did as told again on 2026-11-03, over the cable (2381, 0, 1976 W) and through the dongle (1208.5, 0, 1466 W).
- A Modbus restart in daylight took 181 s from stop to Running, at three runs at gerd. At night it
  takes ~369 s, most of it in Standby before Starting, and **one start command is enough**
  ([the night](../sources/gerd-forced-startup-and-restart-2026-11-22-summary.md)).
- [Register 13017](register-13017.md), the forced startup, is a switch here as on P020 and P023:
  0xAA woke low-SoC standby (Running after 208 s), 0x55 sent it back in 17 s, so P022 is in
  `CONFIRMED_ON_FIRMWARE` ([the night](../sources/gerd-forced-startup-and-restart-2026-11-22-summary.md)).
- [Register 32998](register-32998.md), the site import limit, **holds under a forced charge**: at
  1.00 kW, import 1002 W over the cable and 956-1009 W written through the dongle, at gerd
  ([the run](../sources/gerd-import-limit-2026-11-08-summary.md)). It holds a scheduled charge too,
  through the dongle ([the schedule run](../sources/gerd-import-limit-schedule-2026-11-08-summary.md)).
- [Register 13052](register-13052.md), the forced power, refuses a value above the inverter's rated power
  (8000 W on an SH8.0RT) with 0x04, and stores one above the battery-derived maximum. `battery_max_soc`
  and `battery_min_soc` refuse a step past their maximum; the five power limits store it, as on P023
  ([the day](../sources/gerd-auto-repeat-2026-11-21-summary.md)).
- Forced discharge (1250 W, 1251 W measured), the export limit through the feed-in ratio (1250 W cap,
  1243 W), the charging start threshold and the charge ceiling did as told, from Home Assistant at gerd.
- The discharge windows obey (533.5 W to 0 W and back), and the discharging start threshold stops a
  discharge under it ([the evening](../sources/gerd-t076-2026-11-21-summary.md)).
- **[Register 13080](register-13080.md), the External EMS heartbeat, ends a charge by itself**: 40 written, a 1250 W
  charge over 38 to 40 s later ([the check](../sources/gerd-ems-heartbeat-2026-12-19-summary.md)).

- **Upper bounds, over the cable**: at [gerd](installation-gerd.md) (SBR096, 4860 W battery ceiling) 13058 refuses 101 % with 0x04, while 33047, 33048 and [13052](register-13052.md) store 4960 W and 33149 and 33150 store 1010 W: the inverter does not hold these to the battery, so the integration's own maximum does ([the run](../sources/sh80rt-v112-b001v000p022-3p-gerd-anon-002678-battery-sbr096-meter-direct-lan-5-summary.md)).

- **[The clock](register-5000-to-5005.md) can be set**: a minute ahead in one write, 59 s read back and running on 12 s, at [gerd](installation-gerd.md) over the cable ([the run](../sources/sh80rt-v112-b001v000p022-3p-gerd-anon-002678-battery-sbr096-meter-direct-lan-5-summary.md)), so P022 is in `CONFIRMED_ON_FIRMWARE` for `CLOCK_CONTROL`.

## Diagnoses

- [sh80rt-v112-b001v000p022-3p-gerd-anon-002678-battery-sbr096-meter-direct-lan-5](../sources/sh80rt-v112-b001v000p022-3p-gerd-anon-002678-battery-sbr096-meter-direct-lan-5-summary.md), 2026-12-31, 1.1.0b1, the clock
- [SH6.0RT-20, B001.V000.P022, anonymous, through a Modbus proxy, SBR128](../sources/sh60rt-20-b001v000p022-3p-anonymous-anon-451320-battery-sbr128-meter-direct-lan-summary.md)
- [SH8.0RT-V112, B001.V000.P022, gerd, the inverter's own LAN port](../sources/sh80rt-v112-b001v000p022-3p-gerd-anon-002678-battery-sbr096-meter-direct-lan-summary.md)
- [SH8.0RT-V112, B001.V000.P022, gerd, the inverter's own LAN port, second reading](../sources/sh80rt-v112-b001v000p022-3p-gerd-anon-002678-battery-sbr096-meter-direct-lan-2-summary.md)
- [SH8.0RT-V112, B001.V000.P022, gerd, the inverter's own LAN port, fourth reading](../sources/sh80rt-v112-b001v000p022-3p-gerd-anon-002678-battery-sbr096-meter-direct-lan-4-summary.md)
- [SH8.0RT-V112, B001.V000.P022, gerd, a WiNet-S on WiFi, second reading](../sources/sh80rt-v112-b001v000p022-3p-gerd-anon-002678-battery-sbr096-wallbox-winet-wlan-2-summary.md)
- [SH8.0RT-V112, B001.V000.P022, gerd, the inverter's own LAN port, third reading](../sources/sh80rt-v112-b001v000p022-3p-gerd-anon-002678-battery-sbr096-meter-direct-lan-3-summary.md)
- [SH8.0RT-V112, B001.V000.P022, gerd, a WiNet-S on WiFi, third reading](../sources/sh80rt-v112-b001v000p022-3p-gerd-anon-002678-battery-sbr096-wallbox-winet-wlan-3-summary.md)
- [SH8.0RT-V112, B001.V000.P022, gerd, a WiNet-S over TLS 516, fourth reading](../sources/sh80rt-v112-b001v000p022-3p-gerd-anon-002678-battery-sbr096-wallbox-winet-wlan-4-summary.md)
- [SH8.0RT-V112, B001.V000.P022, gerd, a WiNet-S on WiFi](../sources/sh80rt-v112-b001v000p022-3p-gerd-anon-002678-battery-sbr096-wallbox-winet-wlan-summary.md)
