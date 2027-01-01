---
type: source
title: sh10rs-b000v002p073-1p-bigz2012-anon-100029-battery-sungrow-winet-lan.json
source_path: ../device-diagnosis/results/inverter/sh10rs-b000v002p073-1p-bigz2012-anon-100029-battery-sungrow-winet-lan.json
ingested: '2026-12-29'
created: '2026-12-29'
tags:
  - diagnosis
  - sh10rs
  - sunstone-h-b000-v002-p073
  - bigz2012
  - winet
  - capability-test
  - pv-cut
---

# SH10RS, B000.V002.P073, bigz2012, a WiNet-S2 on Ethernet: the PV cut works on P073

Read 2026-12-28 at 23:53 UTC (schema 34) with a capability test at 2026-12-29 00:07 UTC, in full sun, without the restart:
the owner has servers on the backup circuit. Posted to #786. Source:
`device-diagnosis/results/inverter/sh10rs-b000v002p073-1p-bigz2012-anon-100029-battery-sungrow-winet-lan.json`.

| | |
| --- | --- |
| Installation | [bigz2012](../entities/installation-bigz2012.md) |
| Model | [SH10RS](../entities/device-sh-rs.md), type code `0x0D1B`, single phase |
| Stand-in serial | `anon-100029`, as on [P067](sh10rs-b000v002p067-1p-bigz2012-anon-100029-battery-sungrow-winet-lan-summary.md) |
| Inverter firmware | [`SUNSTONE-H_B000.V002.P073`](../entities/firmware-sunstone-h-b000-v002-p073.md), updated from P067 since |
| Version 1 / 2 | `SUNSTONE-H_01011.02.73` / `SUNSTONE-H_03021.01.18` |
| Battery firmware | `SBRBCU-S_22011.01.30`, unchanged |
| Communication module firmware | `WINET-SV300.001.03.P036` (a WiNet-S2, wired); it was P032 |
| Battery | two [SBR224](../entities/device-sbr-battery.md), 23.4 % |
| At the reading | 9814 W of PV |

## The PV cut works on P073

**10046 W before, 68.5 W during, 10027 W after**, `established: true`. A dongle can answer a written register stale, but
not invent a roof that stops generating, so [31211](../entities/register-31211.md) gains
`SUNSTONE-H_B000.V002.P073` in `CONFIRMED_ON_FIRMWARE` (`src/sungrow_modbus/hybrid_inverter/capabilities.py`).

## Outcome 4 is not a scale fault

| Check | Commanded | Before | During | After | The run's verdict |
| --- | --- | --- | --- | --- | --- |
| Forced charge | 1250 W | 3750 W | **1298 W** | 4332 W | could not tell: the input drifted |
| Forced discharge | 1250 W | -4332 W | **174.5 W** | -4210 W | off by a decade |

- **The discharge was most likely held by the AC side, not by its scale.** The PV alone gave about 10 kW, this
  inverter's rating (register 5001), so little of a battery's discharge could leave it. The same machine gave 1256 W for the same
  1250 W on P067, with 3.5 kW of PV. An inference from the two runs, also the owner's; no run at low PV on P073 has
  shown it.
- 174.5 W is 0.14 of the command and not 0.1: the check took 35 % around a power of ten as that decade. Since
  T-332 (Discharge at full PV) the window is the command's own 25 % (`DECADE_TOLERANCE`,
  `src/sungrow_modbus/capability_test/effects_bracket.py`), and a forced discharge whose PV leaves the inverter's
  rating (5001) no room for it is not commanded, and auto repeat does not start a run for it there, by one rule
  (`room_for_discharge`, `src/sungrow_modbus/capability_test/choosing.py`). Of the committed decade verdicts,
  this is the one that changes; jusmop's 10 W and GalKar's export at 106.5 W for 1250 W stay findings.
- The forced charge landed within 4 % of its command, from a charge that moved by 582 W between before and after.

## The rest of the test

- Backup mode (13075), load control (13011, 13002) and the EMS modes were taken. All ten settings were restored; the
  link dropped once.
- The battery's upper bounds were refused with 0x04 (14056 W at the power limits, 101 % at the maximum SoC). Through a
  dongle the run no longer counts that as the register's answer.
- [13074](../entities/register-13074.md)'s write scale was not measured (feed-in limitation off), the global MPP scan could
  not be seen through the dongle's cache, and the EMS heartbeat check was skipped because the battery was charging.

## What the dongle refuses

As on P067: 2613, 2629, 6227 and 6596, and 6100, 5741 and 5744. The SBR's own block answers at unit 2 and not at 200.
Meter channel 2 reads 0. No mDNS answer this time; the reverse-DNS label is `espressif` again.

## The charge counter is still a wrap short

`total_battery_charge` reads 16,216.0 kWh against 22,217.4 kWh discharged and 20,927.6 kWh charged from PV. A wrap
(6,553.6 kWh) added gives 22,769.6 kWh, which contains both: the fault of
[13042](../concepts/a-million-kwh-is-not-a-reading.md) seen on P067 is on P073 too.
