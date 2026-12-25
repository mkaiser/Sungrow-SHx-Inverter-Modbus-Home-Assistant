---
type: source
title: sh10rt-v112-b001v000p023-3p-anonymous-anon-37645774452-battery-sbr128-meter-direct-lan.json
source_path: ../device-diagnosis/results/inverter/sh10rt-v112-b001v000p023-3p-anonymous-anon-37645774452-battery-sbr128-meter-direct-lan.json
ingested: '2026-12-25'
created: '2026-12-25'
tags:
  - diagnosis
  - sh10rt-v112
  - sapphire-h-b001-v000-p023
  - anonymous
  - direct_lan
  - sbr128
---

# SH10RT-V112, B001.V000.P023, anonymous, the inverter's own LAN port

Read 2026-12-24 at 19:36 UTC by the integration (schema 34), from a Home Assistant **diagnostics download** attached to
issue #822: the `data.diagnosis` section, committed unchanged, so no register dump and no block read test. Signed
`anonymous`; the owner left every question of the diagnosis blank. Source:
`device-diagnosis/results/inverter/sh10rt-v112-b001v000p023-3p-anonymous-anon-37645774452-battery-sbr128-meter-direct-lan.json`.

| | |
| --- | --- |
| Model | [SH10RT-V112](../entities/device-sh-rt.md), type code `0x0E0F`, three phase |
| Stand-in serial | `anon-37645774452` |
| Inverter firmware | [`SAPPHIRE-H_B001.V000.P023`](../entities/firmware-sapphire-h-b001-v000-p023.md), versions 1 and 2 `.95.14`, `SUBCTL-S_04011.01.01` |
| Communication module | `WINET-SV200.001.00.P045`, fitted but not in the path |
| Transport (measured) | the inverter's own LAN port: 6100 answered. The entry's port is 5020, not 502 |
| Battery | [SBR128](../entities/device-sbr-battery.md), four modules at unit 200, SoC 49.4 %, SoH 97 % |
| Cluster | off (33500 = 0x55) |
| Polled | by this Home Assistant throughout, 5/10/60/600 s; all 27 components healthy |

## What it shows

- **All four modules' cell extremes answer**: highest 3.2486-3.2507 V, lowest 3.2452-3.2482 V, a 5.5 mV spread; modules
  5-8 read 0 V and cell type 0, so `fitted_modules` is 1-4. Everything #827 asks for is read here.
- **[13074](../entities/register-13074.md)'s maximum (5623) is 18000 W on a 10 kW inverter**, the limit 16000 W, and 13088
  reads 88.8 %: 16000 / 18000 = 88.9 %, a share of the maximum again, as at mahagon. Read only; no write.
- The plausibility checks found no contradiction over 3070 observations.
- Port 5020 with a direct verdict means a proxy or a port map in front of the LAN port; the owner did not say which.
  The same owner reports unstable connections on 1.0.7 in #826, here and on an SH6.0RT through a WiNet-S.
