---
id: T-211
title: Window sensors behind dongle
status: Ready
assignee: []
created_date: '2026-12-19T10:33:55Z'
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
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Let the forced-charging schedule's sensors and controls show the inverter's words behind a WiNet-S: the poll reads 33208 x12, and a read starting at 33208 or later can get the dongle's own stale copy (bar12: 0 for 13:25-13:50, 59 %; .wiki/wiki/sources/dongle-read-framing-2026-12-19-summary.md), one starting at 33207 or below the real words. Check first that every firmware in the diagnoses answers 33207 in its register dump; a refused first register would lose the block. Same question for 13080 and 31204, wrong there when read alone.
<!-- SECTION:DESCRIPTION:END -->
