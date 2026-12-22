---
type: source
title: sh20t-b000v000p073-3p-maximo101-anon-50230006211-battery-sungrow-winet-lan-2.json
source_path: ../device-diagnosis/results/inverter/sh20t-b000v000p073-3p-maximo101-anon-50230006211-battery-sungrow-winet-lan-2.json
ingested: '2026-12-22'
created: '2026-12-22'
tags:
  - diagnosis
  - sh20t
  - pearl-h-b000-v000-p073
  - maximo101
  - ihomemanager
---

# SH20T, B000.V000.P073, Maximo101, 6 seconds later

The download of the same entry's battery device, read 2026-12-21 at 22:43:13 UTC, posted with
[the first](sh20t-b000v000p073-3p-maximo101-anon-50230006211-battery-sungrow-winet-lan-summary.md) by Maximo101 to issue #786;
its `data.diagnosis` section committed unchanged. Source:
`device-diagnosis/results/inverter/sh20t-b000v000p073-3p-maximo101-anon-50230006211-battery-sungrow-winet-lan-2.json`.

Only the readings moved: the commanded discharge (13051 = 0xBB) fell from 1080 W to 1000 W and the battery followed (1081 W to
1003 W), and [13080](../entities/register-13080.md) fell from 995 to 985 in 6 s -- it counts down on P073, and something had
written it shortly before.
