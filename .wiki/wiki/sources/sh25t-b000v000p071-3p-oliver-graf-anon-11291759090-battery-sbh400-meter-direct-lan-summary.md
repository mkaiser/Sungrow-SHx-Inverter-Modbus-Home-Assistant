---
type: source
title: sh25t-b000v000p071-3p-oliver-graf-anon-11291759090-battery-sbh400-meter-direct-lan.json
source_path: ../device-diagnosis/results/inverter/sh25t-b000v000p071-3p-oliver-graf-anon-11291759090-battery-sbh400-meter-direct-lan.json
ingested: '2026-12-21'
created: '2026-12-21'
tags:
  - diagnosis
  - sh25t
  - pearl-h-b000-v000-p071
  - oliver-graf
  - rs485
  - sbh400
---

# SH25T, B000.V000.P071, Oliver Graf, over RS485, an SBH400

Read 2026-12-21 at 10:05 UTC by the integration, schema 33, posted by oligraf to issue #786; read-only, no capability
test. **The first [SH-T](../entities/device-sh-t.md) read without a module in the path**: a Waveshare gateway (Modbus TCP to RTU) on the
inverter's RS485, by the owner's word, and 6100 answered. The file name says `direct-lan` because the diagnosis cannot
tell the two apart ([transport detection](../concepts/transport-detection.md)).
Source: `device-diagnosis/results/inverter/sh25t-b000v000p071-3p-oliver-graf-anon-11291759090-battery-sbh400-meter-direct-lan.json`.

| What | Value |
| --- | --- |
| Installation | [oliver-graf](../entities/installation-oliver-graf.md) |
| Model | SH25T, type code `0x0E28`, three phase, 25.0 kW |
| Stand-in serial | `anon-11291759090` |
| Firmware | [`PEARL-H_B000.V000.P071`](../entities/firmware-pearl-h-b000-v000-p071.md), version 1 `PEARL-H_01011.01.45`, version 2 `PEARL-H_03011.01.45` |
| Communication module | WiNet-S2, `WINET-SV300.001.03.P033`, fitted and not in the path |
| Battery | [SBH400](../entities/device-sbh-battery.md) at unit 200, eight modules, `SBHBCU-S_22011.04.11`, 40.55 kWh |
| At the time | PV 1445 W on three trackers, battery charging 853 W at 15.8 %, running state `0x8100` |
| Other pollers (owner) | the YAML package, a my-PV AC-Thor |

Every block of the block read test answered in every round: none intermittent, none narrowed, no reconnect.

## What a reading without a module settles

- **33149 and 33150 answer `0xFFFF`**: the T does not have the battery start thresholds, as the capability table says. Every
  SH-T register dump here holds the same word, so the readings through a WiNet-S that "answered" had no value either.
- **6100 and the history block (6227-6637) answer `0xFFFF` throughout**, not a refusal: the T keeps no monthly or yearly
  history, on any path. The diagnosis's own test of the route asks only whether 6100 answers, so it still works.
- **`0x8100` is the T's own word** for Derating Running, in all 220 polls; at the SH-RT it was a dongle's re-encoding
  ([register 13000](../entities/register-13000.md)).
- **13018 answers `0x55`**, 31211 `0x55`, [32998](../entities/register-32998.md) 25.00 kW.
- **The SBH400 answers at unit 200 with its cells and modules**, all eight: highest cell 3.2994 V, lowest 3.2779 V. Its first two modules
  report cell type 74, the other six 66.

## The battery's energy counters disagree

| | Charged | Discharged | Discharged / charged |
| --- | --- | --- | --- |
| Inverter (13041, 13027) | 8284.2 kWh | 8445.6 kWh | 102 % |
| Battery | 8417.5 kWh | 7993.4 kWh | 95 % |

More out than in is not possible over 8000 kWh, so the inverter's pair cannot both be right; the battery's can. The same
lean, smaller, is at [ra1k-0](../entities/installation-ra1k-0.md)'s SH20T with an SBH400 through a dongle: the inverter 12993.8 and 12884.8 kWh, the battery 13183.8
and 12615.8 ([the reading](../sources/sh20t-b000v000p071-3p-ra1k-0-anon-94125810090-battery-sbh400-winet-wlan-summary.md)). The registers are read right on both paths, so it is how the inverter counts.

The inverter's *charged from PV* (8288.2 kWh) stands 4 kWh above its total charge.

## Plausibility

220 observations over 3.6 hours: the power balance, battery and meter checks match; tracker voltage times current "could
not tell" (0.886). Tracker 3 carries a string.

## In the code

The integration's own list in this document calls the battery start thresholds *readable*, because its register dump holds
a word for them. That word is `0xFFFF`, which `src/sungrow_modbus/features.py` (`_dumped`) no longer takes for an answer.
