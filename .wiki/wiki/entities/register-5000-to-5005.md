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
- **Nobody has watched a write.** What a firmware does with one, and whether a WiNet-S sets the clock back afterwards, is
  not measured. The button *Set clock* (`custom_components/sungrow_modbus/inverter_clock.py`) therefore appears
  only on a device whose own capability test watched it (`Capability.CLOCK_CONTROL`, [firmware gating](../concepts/firmware-gating.md)),
  and the check (`src/sungrow_modbus/capability_test/effects_clock.py`) is off until an owner switches it on.

The clock is what the schedules (33208 on for charging, 33151 on for discharging) and the daily counters run on, so the
[capability test](../concepts/capability-test.md) moves it by a minute for some seconds, never in the hour either side of
the inverter's midnight, and [gives it back its offset, not its old time](../concepts/capability-test-restore.md).
