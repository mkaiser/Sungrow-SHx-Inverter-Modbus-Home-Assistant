---
id: T-211
title: Window sensors behind dongle
status: WIP
assignee:
  - '@claude'
created_date: '2026-12-19T10:33:55Z'
updated_date: '2026-12-19T11:12:19Z'
field_updated_at:
  status: '2026-12-19T11:12:19.563Z'
  assignee: '2026-12-19T11:12:19.563Z'
labels:
  - integration
  - agent
milestone: m-4
dependencies: []
priority: medium
ordinal: 90000
workflow_history:
  - at: '2026-12-19T10:33:56Z'
    status: Ready
  - at: '2026-12-19T11:12:19Z'
    from: Ready
    status: WIP
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Let the forced-charging schedule's sensors and controls show the inverter's words behind a WiNet-S: the poll reads 33208 x12, and a read starting at 33208 or later can get the dongle's own stale copy (bar12: 0 for 13:25-13:50, 59 %; .wiki/wiki/sources/dongle-read-framing-2026-12-19-summary.md), one starting at 33207 or below the real words. Check first that every firmware in the diagnoses answers 33207 in its register dump; a refused first register would lose the block. Same question for 13080 and 31204, wrong there when read alone.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-19 12:30 CET: the forced-charging block is read from 33207. Proven read only at bar12 through the WiNet-S: the block, and a new Home Assistant entry, show 13:25-13:50 and 59 % as the cable does, where 33208 x12 shows zeros (.wiki/raw/dongle-window-poll-2026-12-19.md). 33207 answers in all 61 diagnoses that answer 33208. 13080 is read inside 13050 x51, which agrees with the cable, and 31204 is not read by the integration. Archived with this note.
<!-- SECTION:NOTES:END -->
