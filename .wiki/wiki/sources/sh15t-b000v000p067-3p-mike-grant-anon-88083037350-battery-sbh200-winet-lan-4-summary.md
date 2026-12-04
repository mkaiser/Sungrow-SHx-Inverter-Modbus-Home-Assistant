---
type: source
title: sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-4.json
source_path: ../device-diagnosis/results/inverter/sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-4.json
ingested: '2026-12-04'
created: '2026-12-04'
tags:
  - diagnosis
  - sh15t
  - pearl-h-b000-v000-p067
  - mike-grant
  - winet
  - capability-test
  - plausibility
---

# SH15T, B000.V000.P067, Mike Grant, fourth reading: a capability test on 0.1.65

Read 2026-12-04 at 21:43 UTC from Home Assistant (schema 31), with one capability test run at
21:52 UTC and a plausibility block from 2026-11-29 to 2026-12-04, posted to issue #786 by Mike Grant
([comment](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/786#issuecomment-7425352671)).
Source: `device-diagnosis/results/inverter/sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-4.json`.
The same inverter, firmware, battery and WiNet-S2 as [the first reading](sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-summary.md).

**At the time**: night, PV 0 W, SoC 60 %, battery ceiling 2032 W, house load 1405 W, backup mode
`0xAA`, backup reserve (13100) 60 %, EMS mode 0. The forced-charging schedule read as the app left it
(33209-33214: every day, 03:00-03:30, 20 %) but switched off: 33208 `0x55`, where
[the second reading](sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-2-summary.md)
read `0xAA`. The owner reports the backup reserve's move from 5 % to 60 % was their own, set by hand
to charge the battery for later tests.

## The forced-charging schedule: no word of it is written on P067

`conditions.forced_charging_days_write`: [33209](../entities/register-33209.md) written its own
word 1 was **refused with 0x04 by function 0x06 and by 0x10** alike. That is the first block write
asked of a PEARL: 0x10 does not get past the refusal. The check then wrote the start hour, **33210,
22 by 0x06: refused with 0x04**. So the times are refused too, not only the days, and on this
firmware no Modbus write to the schedule has been taken.

## The restore: outcome 5 on 33210

The restore wrote 33210's original 3 back five times, each refused with 0x04; through the dongle it
cannot be read back, so the run reports it as possibly changed and raised a repair ("Not put back:
forced_charging_start_1_hour", value 3). The write the check made was itself refused, and no write to
this block has ever been taken here, so 33210 most likely still holds 3; only a reading over the
inverter's own port or the app's schedule can say. Every other restore was taken: 13059, 13058,
13100, 13074, 13087, 13052, 33047, 32998, 13050 and 13051.

## Writes taken in the first run were refused in this one

| Write | First run (2026-11-29 to 12-01) | This run |
| --- | --- | --- |
| 13059 5 → 3 % | taken | the link dropped |
| 13058 100 → 95 %, 13100 60 → 7 %, 33047 2000 → 200 W, 13052 0 → 2000 W | taken | refused, 0x04 |
| 13074 15000 → 600 W | taken | refused, 0x04, and its scale probe's read of 13074 too |
| 13052 1250 W (forced charge) | taken, obeyed | refused, 0x04 |

Each of those registers then took its own original back at the restore, and 13075, 13011, 13002 and
33179 took their own words, EMS modes 2, 3 and 4, 2132 W to 33047 and to 13052, and the import
limit's 5000 and 5001. A write and a **read** refused with 0x04 on registers that answer in other
runs and other minutes is the pattern of [a busy WiNet-S](../queries/does-a-busy-winet-s-refuse-with-0x04.md)
(the owner lists no other poller, but an APsystems micro-inverter and the app share the house), so
this run's 0x04s settle nothing about the registers. The integration's `features` block reads them
as "write refused" for forced charge and discharge, the SoC limits, the battery power limits and
the feed-in limit.

## The checks that ran

- **Restart**: 13000 read `0x1300` (Key stop) 2.0 s after the stop, generating at 63.1 s and Running
  at 166.7 s; no poll lost the connection; settings survived.
- **Forced discharge** (1250 W): battery 0 W before, during and after, "nothing measurable
  happened".
- **Site import limit** ([32998](../entities/register-32998.md), 2030 W cap): import 2660 W before,
  1412 W during, 2667 W after: it fell 1248 W, to below the cap, "could not tell". The word 0 was
  refused with 0x04, 5000 and 5001 taken.
- **Upper bounds**: 13059 refused 51 % (maximum 50), 13058 refused 101 %; 2132 W, 100 W over the
  ceiling, taken by [33047](../entities/register-33047-and-33048.md) and [13052](../entities/register-13052.md),
  whether stored a dongle cannot say. 33048's was not tried: it holds 15000 W, outside the ceiling.
- **Not run**: the charge ceiling (the battery idle), the export limit's effect (592 W of export
  possible against the 1812 W a cap needs), the PV cut (PV 1 W), the discharge window check
  (battery 0 W), both start thresholds (no answer).

## Plausibility

7651 observations from 2026-11-29 to 2026-12-04: the power balance (0.976), battery V×I (0.947),
tracker V×I (0.938), phase V×I (1.158), the meter's phases (1.003) and its export (1.000), the daily
PV, import and battery counters against power and the lifetime counters against the daily ones all
**matched**; daily and lifetime export were not established (not enough export).
