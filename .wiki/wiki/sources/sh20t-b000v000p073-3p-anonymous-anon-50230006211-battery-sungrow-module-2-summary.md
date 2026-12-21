---
type: source
title: sh20t-b000v000p073-3p-anonymous-anon-50230006211-battery-sungrow-module-2.json
source_path: ../device-diagnosis/results/inverter/sh20t-b000v000p073-3p-anonymous-anon-50230006211-battery-sungrow-module-2.json
ingested: '2026-12-21'
created: '2026-12-21'
tags:
  - diagnosis
  - sh20t
  - pearl-h-b000-v000-p073
  - winet
  - sbr224
  - ihomemanager
---

# SH20T, B000.V000.P073, anonymous, 14 seconds later

Read 2026-12-21 at 03:21:29 UTC, the same entry as [the first reading](sh20t-b000v000p073-3p-anonymous-anon-50230006211-battery-sungrow-module-summary.md), read only.
Source: `device-diagnosis/results/inverter/sh20t-b000v000p073-3p-anonymous-anon-50230006211-battery-sungrow-module-2.json`. Firmware, settings and refusals are the same; what moved:

| What | First | Second |
| --- | --- | --- |
| [13080](../entities/register-13080.md), the heartbeat | 850 | 839 |
| Commanded charge (13052) | 5390 W | 3450 W |
| Battery power | 5392 W charging | 579 W charging |
| Battery level | 98.7 % | 98.9 % |
| Inverter output | 5434 W | 10321 W |
| Backup output, phase A | 77 W | 4962 W |

- **The heartbeat counts down on P073**, by 11 between two polls of a download 14 s apart.
- The manager lowered its charge command as the battery filled; the battery took far less than the second command.
