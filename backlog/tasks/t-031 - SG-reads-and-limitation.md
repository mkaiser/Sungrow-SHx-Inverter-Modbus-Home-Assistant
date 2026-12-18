---
id: T-031
title: SG reads and limitation
status: Dependency
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-18T13:26:06Z'
labels:
  - inverter
  - agent
milestone: m-4
dependencies:
  - T-119
ordinal: 9000
requires:
  - "hands: an SG recording across a sunny day (devices-wanted, row 9)"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Settle what an SG reads and whether its power limitation (holding 5007-5008) may be written ([SG-RS](../../.wiki/wiki/entities/device-sg-rs.md)).

*Unblocked by*: an SG recording across a sunny day (devices-wanted, row 9) and the SG's capability test (T-119 (SG capability test)).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-03 18:50 CET: the recording half arrived (nicklas-la's SG15RT, 2026-12-03): reads under load in `.wiki/raw/nicklas-la-sg15rt-recording-2026-12-03.md`; per-string words 7013/7015/7016 move, their mapping and scale open. The limitation write still waits on T-119 (SG capability test).

2026-12-18 CET: the SG15RT's power limitation obeyed once (nicklas-la, through a WiNet-S, BERYL-S): 2026-12-04 09:12 UTC, 627 W limited to 295 W under 2.1 %, the output back after; readback matched on ten runs, the setting restored every time (.wiki/wiki/sources/sg15rt-3p-nicklas-la-anon-40465845536-6-summary.md). One firmware triple and one transport.
<!-- SECTION:NOTES:END -->
