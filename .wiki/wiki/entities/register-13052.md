---
type: entity
title: Register 13052 (forced charge/discharge power)
tags: [register, holding, write, forced-charge, capability-test]
created: '2026-11-21'
---

# Register 13052 (forced charge/discharge power)

Holding register 13052, the power a forced charge or discharge runs at, 1 W per count, documented as
"0-100 % of BDC rated power". It acts in forced mode (EMS mode 2), and under External EMS (3) and VPP (4) with a charge command
([the External EMS charge](../sources/mkaiser-ems-charge-2026-12-14-summary.md), [the app's rapid charge](../sources/mkaiser-rapid-charge-2026-12-14-summary.md)); in self-consumption the inverter
ignores it. The integration's `battery_forced_charge_discharge_power`, and the power every forced check of
the [capability test](../concepts/capability-test.md) commands through.

## What the hardware does

- **Its hard limit is the inverter's rated power, not the battery's**: on gerd's SH8.0RT-V112
  ([P022](firmware-sapphire-h-b001-v000-p022.md)) 8000 W is stored and 8100, 9000 and 10000 W are
  refused with exception 0x04 ([the day](../sources/gerd-auto-repeat-2026-11-21-summary.md)); on an
  original SH10RT on [P023](firmware-sapphire-h-b001-v000-p023.md) with a 10000 W battery ceiling,
  10100 W is refused with exception 0x04 ([anonymous SH10RT](../sources/sh10rt-b001v000p023-3p-anonymous-anon-72533706553-battery-unknown-meter-direct-lan-summary.md)).
- **The battery-derived maximum is not enforced on SH-RT**: one step over it is stored, on P022 (4960 W over
  4860 W, gerd) and on P023 ([peter-sm](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-14-summary.md)).
  **On the SH10T's [P041](firmware-pearl-h-b001-v001-p041.md) it is**: 1550 W refused with 0x04 over a 1450 W
  maximum, and a 1250 W forced charge refused too, through a WiNet-S2 ([Omar](../sources/sh10t-b001v001p041-3p-omar-anon-60905054500-battery-sbh100-direct-lan-summary.md)).
  **On the SH15T's [P067](firmware-pearl-h-b000-v000-p067.md) it is not refused**: 2078-2113 W, 100 W over each run's
  maximum, taken in 24 runs through a WiNet-S2, whether stored unknown; the 1250 W forced charge obeyed by day and
  at night ([Mike Grant](../sources/sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-summary.md)).
  **On the SH25T's [P071](firmware-pearl-h-b000-v000-p071.md) it is not enforced**: 9970 W stored over 9870 W, over RS485 ([oliver-graf](../sources/sh25t-b000v000p071-3p-oliver-graf-anon-11291759090-battery-sbh400-meter-direct-lan-2-summary.md)).
- **A forced charge may start late, or not at all, from a discharging battery** on P071: 0 W from 8 to 28 s after the command at
  [oliver-graf](../sources/sh25t-b000v000p071-3p-oliver-graf-anon-11291759090-battery-sbh400-meter-direct-lan-2-summary.md), where every other house whose run could tell was at its power within 8 s ([ra1k-0](../sources/sh20t-b000v000p071-3p-ra1k-0-anon-94125810090-battery-sbh400-winet-wlan-3-summary.md) on P071 could not). Open; the capability test now waits 60 s longer.
- **The forced charge obeys on SH6.0RT-V112 P023**: 1248 W for 1250 W at firetribe ([third reading](../sources/sh60rt-v112-b001v000p023-3p-firetribe-anon-56336064800-battery-sbr096-meter-direct-lan-3-summary.md)).
- **A house can hold a value the register would now refuse**: gerd's held 10000 W, written before the
  integration by some other path, so a run that wrote over it could not put it back (exit 5). Such a
  value is written back to itself before a run touches the register, and the register is left out of the
  run if it is refused.
