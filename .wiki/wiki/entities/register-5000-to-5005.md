---
type: entity
title: Registers 5000-5005 (the inverter's clock)
tags: [register, holding, clock, ntp]
created: '2026-12-28'
---

# Registers 5000-5005 (the inverter's clock)

Holding registers 5000 to 5005: year, month, day, hour, minute, second, local time with no zone. The hybrid protocol
([V1.1.17](../sources/hybrid-protocol-v1-1-17-summary.md)) and the SG protocols list them as read-write
in the parameter table, "Receive time synchronization setting of the monitoring system". One block for both kinds
of inverter (`src/sungrow_modbus/clock.py`).

- **How far off clocks are**: of 52 SH inverters in `device-diagnosis/results/`, 17 were within 1 min of the time the
  diagnosis was read, 6 were 1-2 min off, 14 were 2-5 and 15 more than 5, with whole and half hours taken out. An upper
  bound, because the time noted may be later than the reading.
- **No NTP over Modbus.** No Sungrow inverter protocol document names a time server register. It is a setting of the
  Logger's web page, and by a user's account (#833) of the WiNet-S's, with daylight-saving trouble on some older firmware.
- **An SG may not answer all six**: one SG5.0RS dump lacks the month and one SG15RT answers none, so the sensors exist only
  where the six make a date.
- **A write sets it, on [P020](firmware-sapphire-h-b001-v000-p020.md) over the cable**: all six in one write, 60 s ahead, read
  back 59.4 s ahead and ran on for 12 s; set back by its offset within 0.2 s ([the run](../sources/mkaiser-inverter-clock-2026-12-29-summary.md)).
  **And on version 1 [01011.95.03](firmware-sapphire-h-01011-95-03.md)**, an SH8.0RT-V112 over its LAN port: 59.5 s of
  60 s, running on 12 s from there ([Rittek](../sources/sh80rt-v112-3p-rittek-anon-763725-battery-sbr096-meter-direct-lan-summary.md)).
  **And on [P022](firmware-sapphire-h-b001-v000-p022.md) and [P023](firmware-sapphire-h-b001-v000-p023.md)** over the cable:
  59 s, running on 12 s, at [gerd](../sources/sh80rt-v112-b001v000p022-3p-gerd-anon-002678-battery-sbr096-meter-direct-lan-5-summary.md)
  and [bar12](../sources/sh10rt-20-b001v000p023-3p-bar12-anon-812576-battery-sbr096-meter-direct-lan-3-summary.md). **And through a [WiNet-S](device-winet-s.md)**, on
  an SH8.0RT-20 on 01011.95.14: 58.7 s, running on 12 s, given back within 0.7 s ([the run](../sources/sh80rt-20-3p-anonymous-anon-733159-battery-sungrow-direct-lan-2-summary.md)), and again a day
  later ([the run](../sources/sh80rt-20-3p-anderas00001-anon-733159-battery-sungrow-winet-lan-summary.md)). **And on
  [01011.51.04](firmware-sapphire-h-01011-51-04.md)**, an SH10RT-V112 over its LAN port behind a proxy: 59.5 s, running on
  12 s ([JP](../sources/sh10rt-v112-3p-jp-anon-035020-battery-sbr128-meter-winet-lan-2-summary.md)). Whether a
  WiNet-S sets a wrong clock right by itself is not known. The button *Set clock to Home Assistant time*
  (`custom_components/sungrow_modbus/inverter_clock.py`) therefore appears on P020, P022, P023, P071, 95.03 and 51.04, and
  on a device whose own capability test watched it (`Capability.CLOCK_CONTROL`, [firmware gating](../concepts/firmware-gating.md)),
  and the check (`src/sungrow_modbus/capability_test/effects_clock.py`) is off until an owner switches it on.

The clock is what the schedules (33208 on for charging, 33151 on for discharging) and the daily counters run on, so the
[capability test](../concepts/capability-test.md) moves it by a minute for some seconds, never in the hour either side of
the inverter's midnight, and [gives it back its offset, not its old time](../concepts/capability-test-restore.md).
