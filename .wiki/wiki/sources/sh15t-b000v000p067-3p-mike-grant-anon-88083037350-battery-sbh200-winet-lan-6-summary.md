---
type: source
title: sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-6.json
source_path: ../device-diagnosis/results/inverter/sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-6.json
ingested: '2026-12-13'
created: '2026-12-13'
tags:
  - diagnosis
  - sh15t
  - pearl-h-b000-v000-p067
  - mike-grant
  - winet
  - capability-test
  - export-limit
  - plausibility
---

# SH15T, B000.V000.P067, Mike Grant, sixth reading: 45 runs, the export cap watched

Read 2026-12-13 at 18:08 UTC from Home Assistant (schema 32), with 45 capability test runs on auto repeat from
2026-12-12 11:36 to 2026-12-13 18:11 UTC and a plausibility block from 2026-11-29 to 2026-12-13, posted to issue
#786 by Mike Grant ([comment](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/786#issuecomment-7677871441)).
Source: `device-diagnosis/results/inverter/sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-6.json`.
The same inverter, firmware, battery and WiNet-S2 as [the first reading](sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-summary.md);
the owner charged the battery up for the discharge checks.

**Every run ended in outcome 3**, checks skipped or inconclusive; none contradicted another.

## The export cap holds

[13074](../entities/register-13074.md) under a 1250 W cap, through the dongle: by day (run 1, 2026-12-12 11:36 UTC, PV
6.2 kW) export 6268 W before, **1225 W** during, 5584 W after; in the evening (run 44, 2026-12-13 18:02 UTC) 2486 W,
**1251 W**, 2471 W, the export made by discharging 6610 W. So P067 stores the word as handed, watched now and not only
by the no-op probe.

## What else the first run watched

In daylight at 35 % SoC: the forced charge (1999 → 1249 → 1999 W) and the forced discharge (-1999 → 1250 → -2000 W) did
as told, the PV cut took DC power from 8519 W to 16 W and back to 8556 W, 13057 refused 101 % with 0x04, and EMS modes
2, 3 and 4 were taken. 13075, 13011, 13002 and 33179 took their own words.

## What stayed open

- **The battery power limits**: the house holds 15000 W in [33048](../entities/register-33047-and-33048.md) and 13052,
  and up to 3000 W in 33047, above what the test takes for the battery's live limits (charge about 2000-4000 W,
  discharge 12272-13472 W, the discharge from the BMS's discharge current since 0.1.69), so it writes none of them, in
  every run: a restore of a value the inverter may refuse could not be checked through the dongle.
- **The discharge windows away from now**: 33155 refused with 0x04, which through a dongle is no answer.
- [33209](../entities/register-33209.md) refused its own word by 0x06 and by 0x10 in every run, as before.
- 33149 and 33150, the start thresholds, do not answer: this model does not have them.

## Plausibility

20192 observations over 14 days. Power balance (0.985), battery V x I (0.989), tracker V x I (0.956), phase V x I (1.109),
the meter's phases and its export (1.000), and every daily counter with enough energy behind it **matched**; the export
and the midnight reset have too few events. Running states: 0x8200 Dispatch, 0x4000 External EMS (the runs' EMS mode
checks), 0x0800 forced. MPPT3 and MPPT4 carry no string.

## Against the code

Nothing to change: 13074's write scale is probed per device, and P067 is already in `CONFIRMED_ON_FIRMWARE` for the PV cut,
the site import limit and the discharge windows (`src/sungrow_modbus/hybrid_inverter/capabilities.py`). The discharge
bound from the BMS's discharge current (12272-13472 W against a charge bound of about 2000-4000 W) is T-168 (Battery
discharge ceiling) working on this house.
