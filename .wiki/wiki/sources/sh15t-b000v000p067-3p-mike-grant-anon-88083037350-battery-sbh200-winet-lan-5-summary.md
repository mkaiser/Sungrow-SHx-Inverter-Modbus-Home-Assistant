---
type: source
title: sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-5.json
source_path: ../device-diagnosis/results/inverter/sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-5.json
ingested: '2026-12-10'
created: '2026-12-10'
tags:
  - diagnosis
  - sh15t
  - pearl-h-b000-v000-p067
  - mike-grant
  - winet
  - capability-test
  - import-limit
  - plausibility
---

# SH15T, B000.V000.P067, Mike Grant, fifth reading: four runs on 0.1.68, nothing left changed

Read 2026-12-09 at 20:33 UTC from Home Assistant (schema 32), with four capability test runs between 19:48 and
20:34 UTC and a plausibility block from 2026-11-29 to 2026-12-09, posted to issue #786 by Mike Grant
([comment](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/786#issuecomment-7566313581)).
Source: `device-diagnosis/results/inverter/sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-5.json`.
The same inverter, firmware, battery and WiNet-S2 as [the first reading](sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-summary.md).

**At the time**: night, PV 0 W, SoC 30.0 %, backup mode (13075) `0xAA`, backup reserve (13100) 30 %, EMS mode 0, house
load about 12 kW, all of it imported, pack at 6.3 °C. The BMS allowed 7 A of charge and 39 A of discharge at 288.6 V.

**Every run ended in outcome 3**, checks skipped or inconclusive, and every setting was put back, where
[the fourth reading](sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-4-summary.md) ended in outcome 5.

## The fourth reading's open restore is settled

[33210](../entities/register-33209.md), the schedule's start hour the fourth reading could not say was back, reads **3**:
03:00, as the owner set it. Nothing had been changed. 33209 refused its own word with 0x04 by 0x06 and by 0x10 in all four
runs, as before, and 0.1.68 wrote no time.

## The site import limit holds

[32998](../entities/register-32998.md), under a 1250 W forced charge: import 13339 W before, **12132 W under a 12720 W cap**,
13366 W after, each window steady within 32 W. The charge went almost entirely (1207 W of 1250 W), which takes import 588 W
under the cap, so the check shows that the limit acts, not its scale. The fourth reading's check, 2660 → 1412 → 2667 W
under 2030 W, "could not tell", went the same way. Words: 5000 and 5001 taken, 0 refused with 0x04; through a dongle "taken"
does not say stored. The house's own value is 43.47 kW.

## The forced discharge did nothing, at the backup reserve

1250 W commanded: 0 W before, during and after, "nothing measurable happened", which the ledger keeps as settled. **The
battery stood at its backup reserve**, 30.0 % against 30 %, with backup mode on. So it did in the fourth reading (60 % against
60 %), and at 44.2 % against 5 % the same inverter gave 1250 W. It is the reserve, not the command:
[register 13100](../entities/register-13100.md).

## The battery gave 10.7 kW where the test assumed 2 kW

The first run's forced charge opened on a battery **discharging 10687 W**, shortly after the run had written the reserve to
7 % for its readback. The run's `battery_ceiling_w` was 2023 W: the BMS's *charge* current times the voltage (7 A x 289 V),
used for both directions (`ceiling`, `src/sungrow_modbus/battery/power.py`). The SBH200's datasheet power (11880 W) is in
that table but is not used: the battery is trusted to be Sungrow's only where it matches an SBR
(`with_sungrow_battery`, `src/sungrow_modbus/hybrid_inverter/capabilities.py`). The BMS's discharge current allows about
11 kW. So "1920 W is the most this battery will give", and [33048](../entities/register-33047-and-33048.md) "outside 10-2023 W",
are the test's bound, not the battery's. That run's forced charge "could not tell" because of it; the second run's
read 0 → 1249 → 0 W.

## The rest

- **Readbacks matched**: 13059, 13058, 13100, 33047, 13074 and 13052. [13074](../entities/register-13074.md) took its held
  15000 W back as handed, by the no-op probe.
- **Restart**: key stop 2.0 s after the stop, running at 156.6 s, no poll lost, settings survived.
- **Upper bounds**: 13058 refused 101 %; 33047 and 13052 took 2123 W.
- **EMS modes 2, 3 and 4 taken**; 13075, 13011, 13002 and 33179 took their own words.
- **Not run**: the charge ceiling (under 55 %), the export limit's effect (a 12 kW house), the PV cut (night), the discharge
  windows (battery idle).
- The fourth reading's 0x04 refusals of 13058, 13059, 13074 and 13052 did not come back: they were the busy dongle.

## Plausibility

14742 observations over ten days. Power balance (0.994), battery V x I (0.988), tracker V x I (0.960), phase V x I (1.145), the
meter's phases and its export (1.000), and every daily counter with enough energy behind it **matched**; export stays
unestablished. Running states seen: 0x8200 Dispatch, 0x4000 External EMS, 0x0800 forced. MPPT3 and MPPT4 read 0 V in all 1107
daylight polls: no string on either.

**The midnight check reads "off by something else", and is wrong**: on one of four nights the import counter was first polled
at 0.7 kWh, at 00:08, and the check calls anything over 0.5 kWh a counter that did not reset (`daily_resets`,
`src/sungrow_modbus/capability_test/plausibility_relations.py`). It fell from 90.8 kWh, and a house drawing 8 kW imports 0.7 kWh in
five minutes. All counters reset together every night.
