---
type: source
title: s1600s-pvsonnenfreund-anon-067133.json
source_path: ../device-diagnosis/results/micro_inverter/s1600s-pvsonnenfreund-anon-067133.json
ingested: '2026-12-30'
created: '2026-12-30'
tags:
  - diagnosis
  - s1600s
  - microinverter
  - pvsonnenfreund
---

# S1600S on PEARL-S_03001.02.04, PVSonnenfreund: the first microinverter read

The terminal diagnosis (library 1.0.13b1), read 2026-12-30 at 11:02 UTC, at unit 1 on
port 502. One of two units posted together to #786; [the other](s1600s-pvsonnenfreund-anon-335471-summary.md). The owner
replaced the address in the file by hand. Source: `device-diagnosis/results/micro_inverter/s1600s-pvsonnenfreund-anon-067133.json`.

| | |
| --- | --- |
| Installation | [PVSonnenfreund](../entities/installation-pvsonnenfreund.md) |
| Model | [S1600S](../entities/device-s1600s.md), the text at 2516 |
| Stand-in serial | `anon-067133`, the serial at 5378 (blanked in the dump); 2505 holds the same text |
| Firmware | `PEARL-S_03001.02.04`, at 2582 as on a hybrid |

- **No SG or hybrid block**: input 4949-5214 and holding 4999-5158 got no answer. So 4990 and 5000 are absent, as the
  search expects.
- Input 2499-2648, 5215-5258, 5319-6048 and holding 32099-32298 answered, with gaps the diagnosis read as text:
  2505 (the unit's serial again), 2597 and 5800. 2597 and 5800 carry the same text on both units, so neither is the unit's
  own serial.
- 5333-5338 read in pairs (37/435, 37/435, 36/436 on one unit, 8/326, 6/325, 6/300 on the other), 5339 read 0xFFFF;
  5506 read 5 and holding 32214 read 0 on both. Nobody has said what these mean; the dump is raw.
