---
type: entity
title: SBH battery
tags: [battery, sbh, sub-device]
created: '2026-10-29'
---

# SBH battery

The high-voltage pack for the [SH-T](device-sh-t.md), and on an [SH-RS](device-sh-rs.md):
SBH100, SBH150, SBH200, SBH300 and SBH400 in this corpus, all read through a [WiNet-S](device-winet-s.md)
but an SBH400 read over RS485 at [oliver-graf](installation-oliver-graf.md) and one SBH150 read through an [iHomeManager](device-ihomemanager.md) ([the diagnosis](../sources/unknown-1p-anonymous-anon-223557-battery-sbh150-direct-lan-summary.md)). The
diagnosis reads it with the [SBR](device-sbr-battery.md)'s map, so its components carry
`sbr_battery_*` names.

- At [ra1k-0](installation-ra1k-0.md) the SBH400 answered at unit **2**
  through the dongle with the summary block (voltage around 588 V).
- At [BiergitKraft](installation-biergitkraft.md) the SBH100 answered at unit **2** through a
  WiNet-S2 (voltage 143.8 V), and its cells and modules were refused with 0x02
  ([the diagnosis](../sources/sh10t-b001v001p038-3p-biergitkraft-anon-384313-battery-sbh100-winet-lan-summary.md)).
- At [jm493](installation-jm493.md) the SBH200's `sbr_battery_cells` and
  `sbr_battery_modules` did not read. That is the same pattern as an SBR
  behind a dongle.
- **An SBH has cell and module data**: the SBH150 read through an iHomeManager answered both blocks at
  unit 2, three fitted modules each with its highest and lowest cell and a 5.5 mV spread
  ([the diagnosis](../sources/unknown-1p-anonymous-anon-223557-battery-sbh150-direct-lan-summary.md)). So the refusals above are the dongle's, as on an SBR. That reading is a
  proxy's at night, whose live inverter values are not to be trusted
  ([iHomeManager](device-ihomemanager.md)); the cells are the pack's own, read at its own unit.

- **The SBR's scales hold.** Voltage, health and temperature agree with what
  the inverter reports about the same pack ([ra1k-0](../sources/sh20t-b000v000p071-3p-ra1k-0-anon-941258-battery-sbh400-winet-wlan-summary.md), [jm493](../sources/sh15t-b000v000p071-3p-jm493-anon-005782-battery-sbh200-winet-lan-summary.md)).
  The pack's current is positive while discharging, as the inverter's
  `battery_power` is ([jm493](../sources/sh15t-b000v000p071-3p-jm493-anon-005782-battery-sbh200-winet-lan-summary.md)).
- **The pack's state of charge is its own measurement**: jm493's pack said
  85.5 % where the inverter said 80.0 % ([jm493](../sources/sh15t-b000v000p071-3p-jm493-anon-005782-battery-sbh200-winet-lan-summary.md)).
- **Every pack reads over its rating**: 10.13 kWh on an SBH100
  ([BiergitKraft](../sources/sh10t-b001v001p038-3p-biergitkraft-anon-384313-battery-sbh100-winet-lan-summary.md)), 20.27 kWh on an SBH200, 30.41 kWh on an SBH300
  ([Jam3s97](../sources/sh10rs-b000v002p065-1p-jam3s97-anon-351225-battery-sbh300-winet-lan-summary.md)), 40.55 kWh on
  an SBH400 ([jm493](../sources/sh15t-b000v000p071-3p-jm493-anon-005782-battery-sbh200-winet-lan-summary.md), [ra1k-0](../sources/sh20t-b000v000p071-3p-ra1k-0-anon-941258-battery-sbh400-winet-wlan-summary.md)). So `model_for_capacity` names a
  pack within a window either side of its rating, not only below it.

- **Its power limits in Home Assistant are the datasheet's**, 11880 W for an SBH200: the firmware string
  (13280, `SBHBCU-S_...`) names the family and 5639 the size, and the two together settle the 25.34 kWh of
  [bleughb](installation-bleughb.md)'s, which lies between an SBH250 and an SBR256
  ([the reading](../sources/sh10rs-b000v002p057-1p-bleughb-anon-921005-battery-sungrow-winet-wlan-summary.md)).
  A diagnosis's file name goes by the same pair from schema 37; bleughb's, older, keeps `battery-sungrow`
  (`device-diagnosis/reference.md`, *The battery word*).
  The BMS current gave 2023 W for a cold SBH200 that discharged 10687 W
  ([Mike Grant](../sources/sh15t-b000v000p067-3p-mike-grant-anon-880830-battery-sbh200-winet-lan-5-summary.md)).
- **The inverter may still refuse a limit over what the BMS allows now**, as P041 does
  ([registers 33047 and 33048](register-33047-and-33048.md)), so the capability test probes an SBH under
  that live limit, not under the datasheet (`_battery_ceiling`, `src/sungrow_modbus/capability_test/preflight.py`).

- **Without a dongle it answers at unit 200, cells and modules included**: the SBH400 over RS485, eight modules, each with its
  highest and lowest cell ([the reading](../sources/sh25t-b000v000p071-3p-oliver-graf-anon-112917-battery-sbh400-meter-direct-lan-summary.md)). Its own energy counters are the
  plausible ones where the inverter's disagree ([SH-T](device-sh-t.md)).

## What Sungrow's manual and datasheet add

From the user manual Ver15 and the datasheet V3.1 ([summary](../sources/sbh100-400-user-manual-ver15-summary.md)), not measured here:

- **50 A on every model**; the voltages and powers agree with the table in `src/sungrow_modbus/battery/power.py`.
- **Two versions**: the V11 charges from 0 C, the heating V12 from -20 C. A V11 near 0 C therefore has a reason to allow
  little charge, as the cold SBH200 above did. Which version a pack is, no known register says.
- Up to four equal V11 racks go in parallel; a V12 stands alone.
- In Europe it is for the SH-T only; elsewhere the SH-RS too.
- iSolarCloud's codes 2727 to 2730 concern the heating.
