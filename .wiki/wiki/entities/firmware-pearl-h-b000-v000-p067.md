---
type: entity
title: PEARL-H_B000.V000.P067
tags: [firmware, pearl-h-b000-v000-p067]
created: '2026-11-07'
---

# PEARL-H_B000.V000.P067

[SH-T](device-sh-t.md) firmware, a build number below [P071](firmware-pearl-h-b000-v000-p071.md). Read on
an SH25T and an SH15T at [code-imstillalive](installation-code-imstillalive.md), through a
[Logger](device-logger.md), read only; and on an SH15T at [Mike Grant](installation-mike-grant.md), through a
WiNet-S2, with 31 capability test runs. Version 1 is `PEARL-H_01011.95.41` on the SH25T,
`PEARL-H_01011.94.41` on code-imstillalive's SH15T and `PEARL-H_01011.01.41` on Mike Grant's.

- [Register 31211](register-31211.md) answers 0x55 on all three, so P067 is in `ANSWERING`
  (`tests/test_pv_generation_cut.py`). **The cut acts**: 1828 W, 2 W, 1762 W at Mike Grant's, through
  the dongle ([the diagnosis](../sources/sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-summary.md)), so P067 is in `CONFIRMED_ON_FIRMWARE`
  (`src/sungrow_modbus/hybrid_inverter/capabilities.py`).
- Watched at Mike Grant's, also through the dongle: the forced charge (1250 W of 1250 W, by day and at
  night), the forced discharge (1250 W) and moving the discharge windows away from now (1889 W, 0 W,
  1996 W), so P067 is in `CONFIRMED_ON_FIRMWARE` for the discharge windows too; the registers
  (33151-33187) are in no Sungrow document. Writes 100 W above the battery's live ceiling to [33047, 33048](register-33047-and-33048.md)
  and [13052](register-13052.md) were taken, where [P041](firmware-pearl-h-b001-v001-p041.md) refuses
  them; [33209](register-33209.md) refused every write, by 0x10 as by 0x06, and so did 33210, the
  schedule's start hour ([the fourth reading](../sources/sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-4-summary.md)).
- **The site import limit holds** at Mike Grant's: 13339 W, 12132 W under a 12720 W cap, 13366 W, so P067 is in
  `CONFIRMED_ON_FIRMWARE` for it too ([register 32998](register-32998.md)). The forced discharge reads 0 W there when the
  battery is at its [backup reserve](register-13100.md) ([the fifth reading](../sources/sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-5-summary.md)).
- **The app's schedules land in the registers the integration reads**, at Mike Grant's: a forced-charging
  window set in iSolarCloud read back in 33208-33214, and the app's *Allow discharging* window in both the
  weekday (33151-33158) and the weekend (33180-33187) block, its second window zeroed
  ([the reading](../sources/sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-2-summary.md)). A change reached the inverter minutes after the app confirmed it
  ([the next reading](../sources/sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-3-summary.md)). Before it, both windows read 00:00-23:59, not 24:00.
- 33149 and 33150 (battery start power) answer 0xFFFF on both, which decodes as unavailable.
- 13018 answers 85 on both (the SH15T's probe had no answer; its dump read it).
- [Register 13074](register-13074.md) stores the word as handed: a 1250 W cap held export at 1225 W by day and
  1251 W in the evening at Mike Grant's, through the dongle ([the sixth reading](../sources/sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-6-summary.md)).

## Diagnoses

- [SH25T, B000.V000.P067, code-imstillalive, through a Logger1000A](../sources/sh25t-b000v000p067-3p-code-imstillalive-anon-92853701430-battery-unknown-meter-logger-summary.md)
- [SH15T, B000.V000.P067, code-imstillalive, through a Logger1000A](../sources/sh15t-b000v000p067-3p-code-imstillalive-anon-07241574740-battery-unknown-meter-logger-summary.md)
- [SH15T, B000.V000.P067, Mike Grant, through a WiNet-S2 on Ethernet](../sources/sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-summary.md)
- [SH15T, B000.V000.P067, Mike Grant, second reading: the schedules set in iSolarCloud](../sources/sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-2-summary.md)
- [SH15T, B000.V000.P067, Mike Grant, third reading: the discharge window moved again](../sources/sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-3-summary.md)
- [SH15T, B000.V000.P067, Mike Grant, fourth reading: a capability test on 0.1.65](../sources/sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-4-summary.md)
- [SH15T, B000.V000.P067, Mike Grant, fifth reading: four runs on 0.1.68](../sources/sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-5-summary.md)
- [SH15T, B000.V000.P067, Mike Grant, sixth reading: 45 runs, the export cap watched](../sources/sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-6-summary.md)
