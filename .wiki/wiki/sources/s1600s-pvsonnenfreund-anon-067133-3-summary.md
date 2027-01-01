---
type: source
title: s1600s-pvsonnenfreund-anon-067133-3.json
source_path: ../device-diagnosis/results/micro_inverter/s1600s-pvsonnenfreund-anon-067133-3.json
ingested: '2027-01-01'
created: '2027-01-01'
tags:
  - diagnosis
  - s1600s
  - microinverter
  - pvsonnenfreund
  - power-limit
  - read-only
---

# S1600S, PVSonnenfreund: the power limit at 600 W

The terminal diagnosis on library 1.1.0b1, read 2026-12-31 at 10:24 UTC (schema 35), run 2 of three in nine minutes:
between them the owner changed only the power limit in iSolarCloud, the limitation staying on (#841). The others: [run 1](s1600s-pvsonnenfreund-anon-067133-2-summary.md), [run 3](s1600s-pvsonnenfreund-anon-067133-4-summary.md).
The owner removed the address by hand. Source: `device-diagnosis/results/micro_inverter/s1600s-pvsonnenfreund-anon-067133-3.json`. The unit is on
[its first reading](s1600s-pvsonnenfreund-anon-067133-summary.md), a [S1600S](../entities/device-s1600s.md) at
[PVSonnenfreund](../entities/installation-pvsonnenfreund.md), `PEARL-S_03001.02.04`.

With **600 W** set: holding 31206 reads 6000, input 5509 600 and holding 31205 375; holding 31204 reads 170 (on) and
5506 2. The AC power at 5232 was 4 W, far under any limit.
