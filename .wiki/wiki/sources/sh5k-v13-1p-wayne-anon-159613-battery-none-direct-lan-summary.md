---
type: source
title: sh5k-v13-1p-wayne-anon-159613-battery-none-direct-lan.json
source_path: ../device-diagnosis/results/inverter/sh5k-v13-1p-wayne-anon-159613-battery-none-direct-lan.json
ingested: '2026-12-30'
created: '2026-12-30'
tags:
  - diagnosis
  - sh5k-v13
  - sh-k
  - wayne
  - modbus-proxy
---

# SH5K-V13 on LCD_SH5K-V13_V40, Wayne, its own LAN port behind a Modbus proxy: the second K model

Home Assistant's diagnosis, read 2026-12-30 at 02:34 UTC (schema 35), with a capability test at 02:40 UTC that had
nothing to do: no battery. Posted to #786. Source: `device-diagnosis/results/inverter/sh5k-v13-1p-wayne-anon-159613-battery-none-direct-lan.json`.

| | |
| --- | --- |
| Installation | [Wayne](../entities/installation-wayne.md) |
| Model | [SH5K-V13](../entities/device-sh-k.md), type code `0x0D03`, single phase |
| Stand-in serial | `anon-159613` |
| Version 1 / 2 / 3 | `LCD_SH5K-V13_V40` / `MDSP_SH5K-V13_V43` / `SDSP_SH5K-V13_V35` |
| Transport | the inverter's own LAN port (6100 answers), behind a Modbus proxy |
| Battery | none; an Alpha ESS SMILE-B3-Plus is the house's other inverter |

## What did not answer

- **5720, 13200 and 13250-13280 timed out**, 3 of 3 rounds, and 5741 and 5744 got no answer, every neighbour
  answering: what the [SH5K-30](../entities/device-sh-k.md) does. So `LCD_SH5K-V13_V40` joins `ABSENT_ON_FIRMWARE`
  with the same three capabilities (`src/sungrow_modbus/hybrid_inverter/capabilities.py`).
- **The holding blocks 33047, 33149, 33151, 33179 and 33207 timed out too.** Behind a proxy one silence can take the
  next reads with it ([contention](../concepts/contention.md)), so this is not yet evidence of absence; T-321 (K family
  silent block) holds the question.
- **109 of 262 values read None**, the trackers among them: the integration that read it still polled 5720 inside its
  fast input component, so the silence emptied the whole component. That is the owner's "all zeros on the Home tab",
  fixed since 1.0.13b1 (T-321 (K family silent block)).
