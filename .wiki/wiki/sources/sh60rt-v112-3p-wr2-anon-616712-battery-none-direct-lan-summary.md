---
type: source
title: sh60rt-v112-3p-wr2-anon-616712-battery-none-direct-lan.json
source_path: ../device-diagnosis/results/inverter/sh60rt-v112-3p-wr2-anon-616712-battery-none-direct-lan.json
ingested: '2026-12-30'
created: '2026-12-30'
tags:
  - diagnosis
  - sh6.0rt-v112
  - sapphire-h-01011-51-08
  - stefan
  - master-slave
  - modbus-proxy
---

# SH6.0RT-V112 on 01011.51.08, Stefan's client (WR2), its own LAN port behind a Modbus proxy

Home Assistant's diagnosis, read 2026-12-30 at 08:11 UTC (schema 35), read only. One of a
master/slave pair posted to #786 together; [the other](../sources/sh60rt-v112-3p-stefan-anon-722345-battery-sbr128-meter-direct-lan-summary.md). Source:
`device-diagnosis/results/inverter/sh60rt-v112-3p-wr2-anon-616712-battery-none-direct-lan.json`.

| | |
| --- | --- |
| Installation | [Stefan](../entities/installation-stefan.md), the client, without a battery |
| Model | [SH6.0RT-V112](../entities/device-sh-rt.md), type code `0x0E0D`, three phase |
| Stand-in serial | `anon-616712` |
| Version 1 / 2 / 3 | [`SAPPHIRE-H_01011.51.08`](../entities/firmware-sapphire-h-01011-51-08.md) / `SAPPHIRE-H_03011.51.07` / `SUBCTL-S_04011.01.01` |
| Transport | the inverter's own LAN port (6100 answers), behind a Modbus proxy |

- **13200 and 13250-13280 dropped the connection**, 3 of 3 rounds, every other block answering; the same on both
  machines. In `ABSENT_ON_FIRMWARE` (`src/sungrow_modbus/hybrid_inverter/capabilities.py`), as on
  [51.04](../entities/firmware-sapphire-h-01011-51-04.md).
