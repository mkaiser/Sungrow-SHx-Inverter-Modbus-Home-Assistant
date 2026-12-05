---
type: source
title: sh10t-b001v001p041-3p-omar-anon-60905054500-battery-sbh100-winet-lan.json
source_path: ../device-diagnosis/results/inverter/sh10t-b001v001p041-3p-omar-anon-60905054500-battery-sbh100-winet-lan.json
ingested: '2026-12-05'
created: '2026-12-05'
tags:
  - diagnosis
  - sh10t
  - pearl-h-b001-v001-p041
  - omar
  - winet
  - proxy
  - plausibility
---

# SH10T, B001.V001.P041, Omar, second reading, with three days of readings checks

Read 2026-12-04 at 15:27 UTC from Home Assistant (schema 31), read only, posted to issue #786 on 2026-12-05 with a
log and a screenshot of the control dashboard. Source:
`device-diagnosis/results/inverter/sh10t-b001v001p041-3p-omar-anon-60905054500-battery-sbh100-winet-lan.json`.

The same inverter, firmware, battery and WiNet-S2 (`WINET-SV300.001.03.P033`) as
[the first reading](sh10t-b001v001p041-3p-omar-anon-60905054500-battery-sbh100-direct-lan-summary.md). The owner now
answers `winet_lan`, which is what the first reading measured, and names iHomeManager and evcc as the other pollers,
both through the Modbus proxy. No capability test in this one.

## What changed since the first reading

- **No block was intermittent.** With this entry's polling held off, 35 blocks answered in every round and four never
  (2629, 2613, 6227 and 6596, each with 0x02); in the first reading twelve holding blocks came and went with 0x04. Its
  log from 2026-12-05, with this entry polling again, has holding blocks refused with 0x04 now and then (the fast
  holding block twice, the PV cut, the forced-charging window, the import limit, the EV charger, the weekend discharge, the
  clock, the cluster mode), and the four input blocks with 0x02 as in the test: the
  [busy WiNet-S](../queries/does-a-busy-winet-s-refuse-with-0x04.md) pattern, not the firmware.
- **[33209](../entities/register-33209.md) reads 1**, the original that the first reading's second run could not write
  back (outcome 5). The forced-charging window is empty and off (0x55, every time and target 0).
- **13100 (backup reserve) reads 5 %**, the original the first run moved to 7 %. 13059 (minimum SoC) reads 8 %
  where it read 5 %, and 13074 10000 W where it read 8200 W: the owner's or another writer's, as no test ran since.
- 33047 and 33048 still hold 15000 W and 5000 W, the house's own values above the battery's live ceiling.
- The forced command reads 204 (stop) and 13052 0 W, EMS mode 3, load control on (13002 170, mode 2).

## At the time

SoC (13023) **0.0 %** with the pack's own at 8.0 % and the minimum at 8 %: the
[window rule](../entities/register-13023.md) exactly, as the first reading's 13.8 % against the pack's 18.2 % and a
minimum of 5 % (predicted 13.9 %). Battery 144.5 V, 0 W, 7.3 °C; PV 2.5 kWh that day; running state `0x4000`.

## Readings checks, 2026-12-01 09:08 to 2026-12-04 15:26 UTC

4521 observations. **Matched**: battery V × I (0.992), tracker V × I (0.989), phase V × I (1.080), the daily PV,
battery charge and discharge counters against their powers, lifetime PV against daily PV, lifetime counters never
falling (4502 events), the daily counters keeping up with the totals, the battery level following its power, and the
daily reset at midnight (three nights). **Could not tell**: the power balance (house load never reached 500 W).
**Not reached**: everything on the meter, import and export (nothing exported or imported).

- **The daily counters reset by the inverter's clock**: at 23:56 and 23:54 by it on two nights, Home Assistant reading
  00:07 and 00:05; on the third, at 00:05. The clock read 16:24:08 in the diagnosis read at 16:27 local time.
- **Running states**: `0x4000` (Running in External EMS mode) in 4493 polls, `0x4001` (Emergency Charging Operation)
  in 24, `0x8200` (Dispatch Running) in 4. `0x4001` is the first seen in this corpus.
- MPPT3 and MPPT4 read 0 V in all 173 daylight polls: no string on them.

## The network

mDNS from Home Assistant heard the WiNet-S2 (this device), the [AC22E-01](../entities/device-wallbox.md) twice on 516
with unit 248 (the board string names unit 248 and the info string port 516), and the
[iHomeManager](../entities/device-ihomemanager.md) on 502.

## What the owner reports

- On the control dashboard every control, at times, reads *unavailable* (the screenshot: every battery, grid and
  inverter control "Nicht verfügbar", the forced-charging window empty); the YAML package did the same at this house.
- The preview is switched off for now, because an automation charges through the wallbox and the owner was unsure
  whether the preview would interfere.
- Some tests have stood still for two days, which the owner puts down to no sun.
- The wallbox is an AC22E, which this entry does not detect.
