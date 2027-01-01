---
type: source
title: s1600s-pvsonnenfreund-anon-067133-2.json
source_path: ../device-diagnosis/results/micro_inverter/s1600s-pvsonnenfreund-anon-067133-2.json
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

# S1600S, PVSonnenfreund: the power limit at 800 W

The terminal diagnosis on library 1.1.0b1, read 2026-12-31 at 10:19 UTC (schema 35), run 1 of three in nine minutes:
between them the owner changed only the power limit in iSolarCloud, the limitation staying on (#841). The others: [run 2](s1600s-pvsonnenfreund-anon-067133-3-summary.md), [run 3](s1600s-pvsonnenfreund-anon-067133-4-summary.md).
The owner removed the address by hand. Source: `device-diagnosis/results/micro_inverter/s1600s-pvsonnenfreund-anon-067133-2.json`. The unit is on
[its first reading](s1600s-pvsonnenfreund-anon-067133-summary.md), a [S1600S](../entities/device-s1600s.md) at
[PVSonnenfreund](../entities/installation-pvsonnenfreund.md), `PEARL-S_03001.02.04`.

With **800 W** set: holding 31206 reads 8000, input 5509 800 and holding 31205 500; holding 31204 reads 170 (on) and
5506 2. The AC power at 5232 was 11 W, far under any limit.

## What the three runs show

| | 800 W | 600 W | 800 W | |
| --- | --- | --- | --- | --- |
| holding 31206 | 8000 | 6000 | 8000 | the limit, 0.1 W |
| input 5509 | 800 | 600 | 800 | the limit, W |
| holding 31205 | 500 | 375 | 500 | the limit, 0.1 % of the rated 1600 W |
| holding 31204 | 170 | 170 | 170 | the switch, on |
| input 5506 | 2 | 2 | 2 | limitation on |

- **The scales of 31206 and 5509 are settled**, on two values each.
- **31205 is new.** Whether it is a setting of its own or only mirrors 31206 is open; nobody has written any of them.
- The 23 other registers that moved are readings (power, voltage, current, frequency, temperature, yield).
- Whether the limit holds the output back is unmeasured: it gave 4 to 12 W.
