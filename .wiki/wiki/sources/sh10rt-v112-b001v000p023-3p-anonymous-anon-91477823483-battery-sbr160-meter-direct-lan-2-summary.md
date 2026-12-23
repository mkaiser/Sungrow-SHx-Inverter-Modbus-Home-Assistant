---
type: source
title: sh10rt-v112-b001v000p023-3p-anonymous-anon-91477823483-battery-sbr160-meter-direct-lan-2.json
source_path: ../device-diagnosis/results/inverter/sh10rt-v112-b001v000p023-3p-anonymous-anon-91477823483-battery-sbr160-meter-direct-lan-2.json
ingested: '2026-12-23'
created: '2026-12-23'
tags:
  - diagnosis
  - sh10rt-v112
  - sapphire-h-b001-v000-p023
  - anonymous
  - direct_lan
  - capability-test
  - contention
---

# SH10RT-V112, B001.V000.P023, anonymous, the inverter's own LAN port, thirtieth reading

Read 2026-12-23 at 18:30 UTC by the integration on 1.0.2, schema 34, posted by Korsberg to issue #786 (comment 8003768402)
with a screenshot of Home Assistant's health dialog and two log excerpts. Signed `anonymous`, where the twenty-eight
before it were signed `peter_sm`; the stand-in `anon-91477823483` makes it the same inverter. Committed unchanged as `-2`
(the first reading took the plain name). Source:
`device-diagnosis/results/inverter/sh10rt-v112-b001v000p023-3p-anonymous-anon-91477823483-battery-sbr160-meter-direct-lan-2.json`.

| | |
| --- | --- |
| Installation | [peter-sm](../entities/installation-peter-sm.md) |
| Model | [SH10RT-V112](../entities/device-sh-rt.md), three phase |
| Inverter firmware | [`SAPPHIRE-H_B001.V000.P023`](../entities/firmware-sapphire-h-b001-v000-p023.md), versions 1 and 2 `.95.15` |
| Battery | [SBR160](../entities/device-sbr-battery.md), firmware `SBRBCU-S_22011.01.30`, SoC 0 % |
| At the time | Running ([13000](../entities/register-13000.md) = 0x0040), dark, load 1391 W from the grid |
| Other pollers | none given this time (`user_inputs.other_pollers` empty); the owner named the YAML package on another Home Assistant before |

## What it shows

- **Every block answered**, three rounds of two attempts each, with this entry's polling held off: no block silent, none
  intermittent, none narrowed, no reconnect (`block_read_test`). Only input 2612-2660 (protocol 2611-2659) got no answer,
  as on this house before.
- **The owner's log, before the run, is timeouts and nothing else**: `fast_input` (5011, 25) "did not answer" nine times and
  `realtime_input` (13000, 10) once between 17:53 and 19:05 local time, each a 10 s response timeout, and twice "No register
  block answered", every block of one poll lost (`custom_components/sungrow_modbus/coordinator.py`; the coordinator's
  `UpdateFailed`). With the same blocks answering every time once only this entry asks, that is [contention](../concepts/contention.md),
  not a refusal ([a failed read is not a refusal](../concepts/failed-read-is-not-refusal.md)).
- **The health dialog counts *Diagnosis: stop* as a problem**: 319 of 320 entities available, the one missing the stop
  button, which in 1.0.2 reported itself unavailable whenever no diagnosis ran. The diagnosis buttons now stay
  available and refuse a press with nothing to do (`custom_components/sungrow_modbus/diagnosis_entities.py`,
  `_refuse_while_running`).
- **The capability test ran (outcome 3) and checked readbacks only**: the battery was empty, PV 0 W, and the house held
  [33047](../entities/device-sh-rt.md) at 1, that is 10 W, so no forced charge, discharge, export, PV cut or threshold
  check could be made (`capability_test.not_established`). Every readback that ran matched; five forced-charging
  fields were put back, 42 were already as found, no contradiction.
- **A Modbus restart did as it was told**: stopped in 2.0 s, Running again after 363 s, after dark, settings surviving.
- **13074 writes times ten** again: the probe was refused with 0x04 (`export_scale`).
- 33048 holds 810 (8100 W), the [SBR160](../entities/device-sbr-battery.md)'s ceiling in the integration, and
  [32998](../entities/register-32998.md) 1002 (10.02 kW).
- Plausibility, over 518 observations from 10:37 local time: power balance, the meter's phases, meter against export
  power, the imported energy counters and the battery's lifetime counters all matched; nothing contradicted.
