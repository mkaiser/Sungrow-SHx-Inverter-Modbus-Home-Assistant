---
type: source
title: ihomemanager-ihomemanager-sv930-001-00-p023-daniel-j-port503-2.json
source_path: ../device-diagnosis/results/ihomemanager/ihomemanager-ihomemanager-sv930-001-00-p023-daniel-j-port503-2.json
ingested: '2026-12-11'
created: '2026-12-11'
tags:
  - diagnosis
  - ihomemanager
  - daniel-j
---

# iHomeManager, SV930.001.00.P023, Daniel J, port 503, second reading

iHomeManager document, read 2026-12-10 at 20:10 UTC, 67 minutes after the
[first reading](ihomemanager-ihomemanager-sv930-001-00-p023-daniel-j-port503-summary.md), by a plain
*Diagnosis: start* in Home Assistant. The owner replaced the attachment on issue #786 under the same file name;
it is committed beside the first as `-2`. Source:
`device-diagnosis/results/ihomemanager/ihomemanager-ihomemanager-sv930-001-00-p023-daniel-j-port503-2.json`.

Every field and register of the first reading answered again; only live values differ. No capability test ran.

| Reading | Register | First | This one |
| --- | --- | --- | --- |
| inverter / grid / load active power | 8155 / 8157 / 8159 | -0.02 / 0.87 / 0.86 kW | -0.02 / **0.46** / 0.43 kW |
| phase powers A, B, C | 8559, 8561, 8563 | 73, 643, 163 W | 72, 200, 188 W |
| grid import / export energy | 8176 / 8178 | 1496.3 / 1838.9 kWh | **1497.7** / 1838.9 kWh |
| battery power, level, max discharge | 8161, 8163, 8153 | 0.0 kW, 10 %, 0.0 kW | the same |
| charger status / mode / enabled | 8552 / 8048 / 8049 | 0 / 0xA0 / 0x55 | the same |

## What it settles

- **8157 is positive on import, again**: 0.46 kW of grid and -0.02 kW of inverters make the load's 0.43 kW,
  the phase powers sum to 460 W, and the import counter rose 1.4 kWh in 67 minutes, about the 0.4-0.9 kW
  read. Export stayed at 1838.9 kWh.
- **The charger registers with no Sungrow charger**: the owner has a Hager witty share and no Sungrow wallbox
  (#786, 2026-12-11), so 8552 = 0, 8048 = 0xA0 and 8049 = 0x55 are what an iHomeManager holds with none.
