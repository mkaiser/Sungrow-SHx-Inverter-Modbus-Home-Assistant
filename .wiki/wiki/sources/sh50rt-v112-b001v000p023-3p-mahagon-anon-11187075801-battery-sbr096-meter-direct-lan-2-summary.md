---
type: source
title: sh50rt-v112-b001v000p023-3p-mahagon-anon-11187075801-battery-sbr096-meter-direct-lan-2.json
source_path: ../device-diagnosis/results/inverter/sh50rt-v112-b001v000p023-3p-mahagon-anon-11187075801-battery-sbr096-meter-direct-lan-2.json
ingested: '2026-12-24'
created: '2026-12-24'
tags:
  - diagnosis
  - sh5.0rt-v112
  - sapphire-h-b001-v000-p023
  - mahagon
  - direct_lan
  - capability-test
---

# SH5.0RT-V112, B001.V000.P023, mahagon, the inverter's own LAN port, second reading

Read 2026-12-24 at 11:38 UTC by the integration, schema 34, posted to issue #786 (comment 8034622499): **the first
capability test on a 5 kW inverter**, after two read-only diagnoses on 2026-11-04. Source:
`device-diagnosis/results/inverter/sh50rt-v112-b001v000p023-3p-mahagon-anon-11187075801-battery-sbr096-meter-direct-lan-2.json`.

| | |
| --- | --- |
| Installation | [mahagon](../entities/installation-mahagon.md) |
| Model | [SH5.0RT-V112](../entities/device-sh-rt.md), type code `0x0E0C`, three phase 3P4L, rated 5000 W |
| Inverter firmware | [`SAPPHIRE-H_B001.V000.P023`](../entities/firmware-sapphire-h-b001-v000-p023.md), versions 1 and 2 `.95.14` |
| Battery | [SBR096](../entities/device-sbr-battery.md), three modules, SoC 0 %, SoH 98 % |
| At the time | PV 269 W, load 168 W |
| Other pollers | the owner left both answers of the comment's template standing ("none / YAML package still active"), so not known |

## What it shows

- **Every block answered** in three rounds, nothing intermittent, no reconnect; on 2026-11-04 thirty were read
  inconsistently in one round.
- **[13074](../entities/register-13074.md) writes ten watts per count here too**: the probe was refused with 0x04, and the
  readback of 600 W matched, where 0.1 % of the 5000 W rating would have read 300 W.
- **The feed-in ratio (13088) is a share of 13074's maximum, not of the rating**: 99 % was written, and 13074 went from
  6020 W to 5950 W, 99 % of 6020 W (5960 W) less one step of 10 W. 13088 then read 98.8 %, which is 5950 of 6020. The
  document's verdict says "nothing measurable happened" and "4950 W would follow": the check reckoned with the rating
  and wanted the exact ratio back. The write worked; `src/sungrow_modbus/capability_test/writepath.py` now judges it so.
- **As commanded, over the cable**: a forced charge of 1250 W (0 to 1250.0 W), the forced-charging window (4861 W), the
  [site import limit](../entities/register-32998.md) (1299 W to 678.5 W for 670 W, back to 1307 W), and the EMS heartbeat
  (13080), which ended a charge between 41 and 43 s with 40 s written.
- **A Modbus restart did as it was told**: stopped in 2.0 s, Running again after 341 s, settings surviving.
- **Bounds**: 13058 refuses 101 %; 33047, 33048 and 13052 store 4960 W above the pack's 4860 W, 33149 and 33150 store
  1010 W. 32998 refuses 0 and 5001 and takes 5000.
- **Not checked**, the battery empty and little sun: forced discharge, the export limit, the PV cut, the discharge windows
  and the start thresholds. The owner offers a repeat on a sunny day.
- Plausibility over 1238 observations: power balance, the meter's phases, meter against export power and daily import
  all matched.
