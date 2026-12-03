---
type: source
title: sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-2.json
source_path: ../device-diagnosis/results/inverter/sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-2.json
ingested: '2026-12-03'
created: '2026-12-03'
tags:
  - diagnosis
  - sh15t
  - pearl-h-b000-v000-p067
  - mike-grant
  - winet
  - forced-charging
  - discharge-schedule
---

# SH15T, B000.V000.P067, Mike Grant, second reading: the schedules set in iSolarCloud

Read 2026-12-03 at 07:10 UTC from Home Assistant (schema 31), read only, posted to issue #786 with a
screenshot of the app. Asked for: set a forced-charging window and change a discharge time in
iSolarCloud, then read what the inverter holds. Source:
`device-diagnosis/results/inverter/sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-2.json`.
The third reading, six minutes later with the discharge window moved again, is
[its own page](sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-3-summary.md).

| | |
| --- | --- |
| Installation | [Mike Grant](../entities/installation-mike-grant.md) |
| Model | [SH15T](../entities/device-sh-t.md), type code `0x0E25` |
| Stand-in serial | `anon-88083037350` |
| Inverter firmware | [`PEARL-H_B000.V000.P067`](../entities/firmware-pearl-h-b000-v000-p067.md), as in [the first reading](sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-summary.md) |
| Communication module | [WiNet-S](../entities/device-winet-s.md)2, `WINET-SV300.001.03.P030`; 6100 refused |
| At the time | SoC 52 %, battery idle, load 1400 W, no PV, EMS mode 0, backup mode 0xAA, 13000 `0x8200` |

**Did not answer:** the battery and sub-controller firmware blocks (2629, 2613) and the PV and
export-from-PV history (6227, 6596), refused with 0x02 in all three rounds, as in the first reading.
No block intermittent, no reconnect.

## What the app set, and where it landed

The app (Self-consumption, *Repeated: Every day*) showed *Allow discharging* 01:00-02:00 and *Forced
charging* 03:00-03:30; the owner set the target to 20 % (#786). Against the first reading of
2026-12-01, the holding registers that changed:

| Registers | 2026-12-01 | This reading | Meaning |
| --- | --- | --- | --- |
| [33208](../entities/register-33209.md) | 0x55 | **0xAA** | forced charging on |
| 33209 | 1 | 1 | every day: the app's choice reads 1, as Sungrow's protocol has it |
| 33210-33213 | 00:00-00:00 | **03:00-03:30** | window 1 |
| 33214 | 0 | **20** | window 1's target, % |
| 33215-33219 | 0 | 0 | window 2 unused |
| 33151-33154 | 00:00-23:59 | **01:00-02:00** | weekday discharge window 1 |
| 33155-33158 | 00:00-23:59 | **00:00-00:00** | weekday window 2, cleared |
| 33180-33187 | as 33151-33158 | as 33151-33158 | the weekend block, written the same; its enable 33179 stayed 0xAA |
| 13100, holding 33001 | 5 | **60** | the backup reserve, and its mirror |

So on PEARL P067 **the forced-charging block 33208-33214 is the schedule the app sets**, at the
addresses and in the layout `InverterForcedCharging` reads
(`src/sungrow_modbus/hybrid_inverter/registers.py`), while every Modbus write to 33209 there was
refused ([33209](../entities/register-33209.md)). And the app's *Allow discharging* window is
33151-33187: one window, written to both the weekday and the weekend block, the second window of
each zeroed.

**Not explained:** 13100 (backup reserve) moved from 5 % to 60 %, and holding 33001 with it. The
owner did not mention it. Holding 33001 read the same as 13100 in all 71 committed diagnoses that
dump both, values 0 to 15, so it is a mirror of the reserve; what set 60 % is a query for the owner.

**Not settled here:** whether a 0x10 block write of 33208-33214 is taken where 0x06 is refused, and
how the days word encodes *weekdays* (the app's every day reads 1, as before).
