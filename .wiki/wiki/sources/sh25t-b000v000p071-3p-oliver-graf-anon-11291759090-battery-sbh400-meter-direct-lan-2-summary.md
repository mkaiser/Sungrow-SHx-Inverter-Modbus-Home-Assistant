---
type: source
title: sh25t-b000v000p071-3p-oliver-graf-anon-11291759090-battery-sbh400-meter-direct-lan-2.json
source_path: ../device-diagnosis/results/inverter/sh25t-b000v000p071-3p-oliver-graf-anon-11291759090-battery-sbh400-meter-direct-lan-2.json
ingested: '2026-12-21'
created: '2026-12-21'
tags:
  - diagnosis
  - sh25t
  - pearl-h-b000-v000-p071
  - oliver-graf
  - rs485
  - sbh400
  - capability-test
---

# SH25T, B000.V000.P071, Oliver Graf, over RS485, second reading: the extended test

Read 2026-12-21 at 11:24 UTC by the integration, schema 33, posted by oligraf to issue #786, about 80 minutes after the
[first reading](../sources/sh25t-b000v000p071-3p-oliver-graf-anon-11291759090-battery-sbh400-meter-direct-lan-summary.md). **The first capability test of an [SH-T](../entities/device-sh-t.md) without a module in the
path**, so its readbacks and refusals count. Two runs, 11:18 and 11:25 UTC, outcome 3 (checks skipped), every setting put back.
Source: `device-diagnosis/results/inverter/sh25t-b000v000p071-3p-oliver-graf-anon-11291759090-battery-sbh400-meter-direct-lan-2.json`.

| What | Value |
| --- | --- |
| Installation | [oliver-graf](../entities/installation-oliver-graf.md) |
| Model | SH25T, stand-in `anon-11291759090` |
| Firmware | [`PEARL-H_B000.V000.P071`](../entities/firmware-pearl-h-b000-v000-p071.md) |
| Battery | [SBH400](../entities/device-sbh-battery.md), 17.2 % and 17.4 %; minimum 5 %, backup mode on, reserve 15 % |
| At the time | PV 2326 W and 1927 W, nothing exported; the YAML package was off (owner) |

## Seven settings stored as written

| Register | Written | Raw word |
| --- | --- | --- |
| 13059 minimum SoC | 3 % | 30 |
| 13058 maximum SoC | 95 % | 950 |
| [13100](../entities/register-13100.md) backup reserve | 7 % | 7 |
| [33047](../entities/register-33047-and-33048.md) charge limit | 900 W | 90 |
| 33048 discharge limit | 2800 W | 280 |
| [13074](../entities/register-13074.md) export limit | 600 W | **600** |
| [13052](../entities/register-13052.md) forced power | 800 W | 800 |

**13074 is stored as handed**: the probe's held 17900 written back was accepted, and 600 read back as 600.

## What acted

- **The PV cut** ([31211](../entities/register-31211.md)): 2274 W, 0 W, 2396.5 W.
- **The forced charge, the first time, did not start in the time it was watched.** Battery, charging positive: -119.5 W before,
  exactly 0 W in every sample from 8 to 28 s after the command (1250 W), -213.5 W after. The battery stopped following the
  house, so forced mode took hold, but no charge came. The verdict "nothing measurable happened" is of that window only.
- **Seven minutes later a forced charge acted**, by the grid: the import limit check commanded 1250 W with the
  battery already charging about 680 W, and the house imported 642 W, nothing having been imported before. PV 1927 W less
  losses, against a house of about 1100 W and 1250 W of charge, leaves about 600 W to import. The battery's own power was not recorded.

So the inverter obeys. Why the first did not start is **not settled**: a battery slow to turn from discharging to charging, or a
command word that was lost, since forced mode with the command at stop also holds a battery at 0 W. The run read neither
13050 nor 13051 back. Every other house whose run could tell was at its power within 8 s, from a discharging battery too, an SH-T on P067
included. The one other forced charge from a discharging battery on P071 could not tell: -1612 W, -854 W, -794 W at
[ra1k-0](../sources/sh20t-b000v000p071-3p-ra1k-0-anon-94125810090-battery-sbh400-winet-wlan-3-summary.md), through a WiNet-S whose 13052 read 2600.

## Refused, over a cable

- **[33209](../entities/register-33209.md)**, its own word, by 0x06 and by 0x10, and window 2's 33215-33219: all 0x04.
- 13058 refused 101 %; 33048 refused 29130 W over 29030 W. **33047 and 13052 stored 9970 W over 9870 W**: not enforced.
- Taken, each its own word: 13075, 13011, 13002, 33179. EMS modes 2, 3 and 4 were taken.

## Not measured

The forced discharge and the charge ceiling (battery too low), the export limit (nothing exported), the discharge
window, the import limit (642 W is too little), the EMS heartbeat (battery already charging), a restart (not asked for).

## Plausibility

292 observations over 4.9 hours, all `0x8100`: the power balance, battery, tracker, phase and meter checks match. Trackers 1, 2 and 3 carry
strings; the owner has two parallel strings of 17 modules on tracker 1, and 17 each on 2 and 3.

## In the code

The forced checks now wait up to 60 s for the battery and read 13050 and 13051 back before they say that nothing
happened: T-235 (Slow forced charge).
