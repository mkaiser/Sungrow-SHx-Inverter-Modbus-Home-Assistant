---
type: source
title: sh60rt-v112-3p-stefan-anon-722345-battery-sbr128-meter-direct-lan.json
source_path: ../device-diagnosis/results/inverter/sh60rt-v112-3p-stefan-anon-722345-battery-sbr128-meter-direct-lan.json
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

# SH6.0RT-V112 on 01011.51.08, Stefan's host, its own LAN port behind a Modbus proxy

Home Assistant's diagnosis, read 2026-12-30 at 08:12 UTC (schema 35), read only. One of a
master/slave pair posted to #786 together; [the other](../sources/sh60rt-v112-3p-wr2-anon-616712-battery-none-direct-lan-summary.md). Source:
`device-diagnosis/results/inverter/sh60rt-v112-3p-stefan-anon-722345-battery-sbr128-meter-direct-lan.json`.

| | |
| --- | --- |
| Installation | [Stefan](../entities/installation-stefan.md), the host, with an [SBR128](../entities/device-sbr-battery.md) at unit 200 and the meter |
| Model | [SH6.0RT-V112](../entities/device-sh-rt.md), type code `0x0E0D`, three phase |
| Stand-in serial | `anon-722345` |
| Version 1 / 2 / 3 | [`SAPPHIRE-H_01011.51.08`](../entities/firmware-sapphire-h-01011-51-08.md) / `SAPPHIRE-H_03011.51.07` / `SUBCTL-S_04011.01.01` |
| Battery firmware | `SBRBCU-S_22011.01.24` (version 4) |
| Transport | the inverter's own LAN port (6100 answers), behind a Modbus proxy |

- **13200 and 13250-13280 dropped the connection**, 3 of 3 rounds, every other block answering; the same on both
  machines. In `ABSENT_ON_FIRMWARE` (`src/sungrow_modbus/hybrid_inverter/capabilities.py`), as on
  [51.04](../entities/firmware-sapphire-h-01011-51-04.md).
- The fault word 13050 answered in some rounds and not in others.
