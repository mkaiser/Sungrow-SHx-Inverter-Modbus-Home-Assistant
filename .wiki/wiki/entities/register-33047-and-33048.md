---
type: entity
title: Registers 33047 and 33048 (battery charge and discharge power limits)
tags: [register, holding, write, battery, capability-test, restore]
created: '2026-11-29'
---

# Registers 33047 and 33048 (battery charge and discharge power limits)

Holding registers 33047 and 33048 (protocol 33046 and 33047), the most the battery may charge and discharge at,
10 W per count: the integration's `battery_max_charge_power` and `battery_max_discharge_power`
(`src/sungrow_modbus/hybrid_inverter/registers.py`, `InverterBatteryPowerLimits`). An SH5K-V13 without a
battery never answers them ([SH-K](device-sh-k.md)), so they are a component of their own.

## Whether the battery's ceiling is enforced depends on the firmware

| Firmware | A write above the run's maximum | Measured at |
| --- | --- | --- |
| SH-RT [P022](firmware-sapphire-h-b001-v000-p022.md), [P023](firmware-sapphire-h-b001-v000-p023.md) | **stored**: 4960 W over 4860 W; also 10100 W over 10000 W on SH10RT P023 (unenforced even above the inverter's rating, unlike [13052](register-13052.md)) | gerd; [firetribe](../sources/sh60rt-v112-b001v000p023-3p-firetribe-anon-563360-battery-sbr096-meter-direct-lan-3-summary.md); [anonymous SH10RT](../sources/sh10rt-b001v000p023-3p-anonymous-anon-725337-battery-unknown-meter-direct-lan-summary.md) |
| SH-T [P067](firmware-pearl-h-b000-v000-p067.md) | **taken** (stored unknown through the dongle): 2101-2166 W on 33047 and 2113 W on 33048, 100 W over the live ceiling; **30000 W refused** with 0x04 | [Mike Grant](../sources/sh15t-b000v000p067-3p-mike-grant-anon-880830-battery-sbh200-winet-lan-summary.md), through a WiNet-S2 |
| SH-T [P071](firmware-pearl-h-b000-v000-p071.md) | 33047 **stored** 9970 W over 9870 W; 33048 **refused** 29130 W over 29030 W with 0x04 | [oliver-graf](../sources/sh25t-b000v000p071-3p-oliver-graf-anon-112917-battery-sbh400-meter-direct-lan-2-summary.md), over RS485 |
| SH-T [P041](firmware-pearl-h-b001-v001-p041.md) | **refused** with 0x04: 1550 W over 1450 W, the battery's live ceiling at 5-14 % | [Omar](../sources/sh10t-b001v001p041-3p-omar-anon-609050-battery-sbh100-direct-lan-summary.md), through a WiNet-S2 |

In Home Assistant a Sungrow pack's datasheet power bounds both numbers instead ([SBR](device-sbr-battery.md),
[SBH](device-sbh-battery.md)); the live ceilings bound the others, and the capability test's probes of an SBH.

**Charge and discharge have a live ceiling each**: the BMS's current for that direction times the voltage (`ceiling`,
`src/sungrow_modbus/battery/power.py`). Every ceiling in the table above is the charge one, which runs up to 0.1.68 used for both.
In a cold pack the two are far apart: at Mike Grant's, at 6.3 °C, the BMS
allowed 7 A of charge and 39 A of discharge, and the battery discharged **10687 W** against a ceiling of 2023 W
([the reading](../sources/sh15t-b000v000p067-3p-mike-grant-anon-880830-battery-sbh200-winet-lan-5-summary.md)). So 33048's
15000 W there is above the 11 kW of the discharge ceiling, not six times it. [13052](register-13052.md) is one register for both
directions: the integration bounds it by the discharge while the command says discharge, and by the charge otherwise.

## The charge limit is obeyed within a minute

At [peter-sm](installation-peter-sm.md) on P023 an automation raised 33047 by 200 W a minute while the battery charged, and each minute's
charge was the limit less 1 or 2 W, from 410 to 2810 W ([the reading](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-23-summary.md)).

## A held value a write cannot return

The charge figures below are the inverter's rated battery charge power in Sungrow's manual: 15000 W for an SH10T,
30000 W for an SH15T ([the manual](../sources/sh-rt-sh-t-sh-rs-user-manuals-summary.md)).

Omar's house held **15000 W and 5000 W**, far above the live 1450-1482 W ceiling; a write of either is refused. The
first run (2026-11-29 08:55) tried to write them back five times each and ended in outcome 5, the state unknowable
through the dongle. Its own writes, 1550 W, had been refused, and the diagnosis three hours later read 15000 and 5000:
most likely the registers never changed. The second run left them alone, as the capability test now does with a held
value the device will not take back (as gerd's 10000 W on [13052](register-13052.md)): "the house's own value is one
the device does not take back now, so a restore could not return it".

Mike Grant's house held **30000 W and 15000 W** against a ~2013 W ceiling. The first run (0.1.58) wrote its upper
bound, 2113 W, to both, though its notes said it would leave them alone, and writing 30000 and 15000 back was
refused five times each: outcome 5. A day later 33047 read 2000 W, neither the house's 30000 nor the 2113 written,
and 33048 15000 W ([the diagnosis](../sources/sh15t-b000v000p067-3p-mike-grant-anon-880830-battery-sbh200-winet-lan-summary.md)). The later runs tried 33047's upper bound only while it held 2000 W,
and left 33048 alone.

## The rating in 5628 is not the datasheet's

On every SH-RT diagnosis that reads it, 5628 (*BDC rated power*) equals the AC rating: 5000, 6000, 8000 or 10000 W. The
datasheet ([summary](../sources/sh-rt-v17-and-sh8-10rs-v2-datasheets-summary.md)) allows the battery more: 7500 W charging and 6000 W discharging on an SH5.0RT, 9000 and 7200 W on an
SH6.0RT, 10600 W both ways on the two larger. 33047 and 33048 read 10600 W on SH5.0RT, SH6.0RT and SH10RT alike, for example
on [mahagon](installation-mahagon.md)'s SH5.0RT and [firetribe](installation-firetribe.md)'s SH6.0RT, so a value there
can be more than the inverter does. The specification gives 5628 as the top of the range. The integration
goes past it on an SH-RT for these two registers alone, to the datasheet's figures and never past the pack's own limit
(`SH_RT_BATTERY_W`, `ceiling` in `src/sungrow_modbus/battery/power.py`): P023 stored 10100 W over a 10000 W rating (the
table above) and refused it on [13052](register-13052.md), which stays at 5628. No diagnosis has shown a battery running
above the AC rating. On the SH-RS 5628 reads 0.
