---
type: source
title: sh80rt-20-3p-anonymous-anon-733159-battery-sungrow-direct-lan-2.json
source_path: ../device-diagnosis/results/inverter/sh80rt-20-3p-anonymous-anon-733159-battery-sungrow-direct-lan-2.json
ingested: '2027-01-01'
created: '2027-01-01'
tags:
  - diagnosis
  - sh80rt-20
  - sapphire-h-b001-v000-p023
  - winet-s
  - capability-test
---

# SH8.0RT-20 on 01011.95.14, second reading: the clock set through a WiNet-S

The same house as [the first reading](sh80rt-20-3p-anonymous-anon-733159-battery-sungrow-direct-lan-summary.md), read
2027-01-01 at 18:19 UTC (schema 35), still on library 1.1.0, posted to #786. Source:
`device-diagnosis/results/inverter/sh80rt-20-3p-anonymous-anon-733159-battery-sungrow-direct-lan-2.json`.

| | |
| --- | --- |
| Model | [SH8.0RT-20](../entities/device-sh-rt.md), type code `0x0E12` |
| Stand-in serial | `anon-733159` |
| Firmware | version 1 `SAPPHIRE-H_01011.95.14`, unchanged; 13250 refused |
| Battery | an [SBR](../entities/device-sbr-battery.md) at unit 2; 0.6 % on the inverter, 5.6 % on the pack |
| Transport | the same [WiNet-S](../entities/device-winet-s.md), 6100 refused |
| Capability test | outcome 3 (checks skipped or inconclusive), everything put back |

## What is new

- **[The clock](../entities/register-5000-to-5005.md) can be set through a WiNet-S**: 60 s ahead in one write, 58.7 s read
  back, running on 12 s from there, and given back its offset within 0.7 s. An old copy cannot run on, so this read-back is
  evidence where a dongle's usually is not. The first WiNet-S it was tried on.
- **The clock was right before the test**: 3598.9 s ahead of UTC is Central European Time, 1.1 s slow.
- **13036 still reads 8.0 kWh** a day and a midnight later, while its total rose 6.1 kWh; the daily direct consumption
  (input 13017) still 2.5 kWh, its total 1.0 kWh up. T-229 (Stuck daily counters), T-380 (Stuck direct consumption).

## What repeats

- **The same refusals with 0x00**: 5115, 5214, 5242, 13200, 13250, 13265, 13280, and 5631 alone. Of the blocks read 13 never
  answered and none came and went, so the refusals are the dongle's rule and not its load.
- Without 13020 in the fast block no battery is granted, and every battery check was left out again. This is 1.1.0: whether
  the components of their own (`layout.ISOLATE`) bring the values back here is not shown by it.
- [Register 13017](../entities/register-13017.md) (holding) woke it again: out of standby after 198 s, running after 286 s,
  back 18 s after 0x55.
- The restart: stopped after 2 s, running again after 183 s (368 s in the first reading), the settings kept.
- [Register 13074](../entities/register-13074.md): the probe's own word came back with 0x00 again, and nothing was written.
