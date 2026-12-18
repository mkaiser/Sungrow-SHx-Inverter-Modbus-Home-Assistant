---
id: T-031
title: SG reads and limitation
status: Decision
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-18T22:16:52Z'
labels:
  - inverter
  - agent
milestone: m-1
dependencies: []
priority: medium
ordinal: 9000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide whether the SG's power limitation (holding 5007-5008) becomes a control on the SG15RT's firmware ([SG-RT](../../.wiki/wiki/entities/device-sg-rt.md)).

Watched once, through a WiNet-S: 627 W cut to 295 W on 2026-12-04, back after the restore, readback matched on ten runs. An SG15RT-P2 refused both registers through a WiNet-S2. A control would be gated on the watched firmware alone; waiting for a second firmware is the alternative. Open beside it: the mapping and scale of the per-string words 7013, 7015 and 7016.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-03 18:50 CET: the recording half arrived (nicklas-la's SG15RT, 2026-12-03): reads under load in `.wiki/raw/nicklas-la-sg15rt-recording-2026-12-03.md`; per-string words 7013/7015/7016 move, their mapping and scale open. The limitation write still waits on T-119 (SG capability test).

2026-12-18 CET: the SG15RT's power limitation obeyed once (nicklas-la, through a WiNet-S, BERYL-S): 2026-12-04 09:12 UTC, 627 W limited to 295 W under 2.1 %, the output back after; readback matched on ten runs, the setting restored every time (.wiki/wiki/sources/sg15rt-3p-nicklas-la-anon-40465845536-6-summary.md). One firmware triple and one transport.
<!-- SECTION:NOTES:END -->
