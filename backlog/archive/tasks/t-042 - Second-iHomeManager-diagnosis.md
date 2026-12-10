---
id: T-042
title: Second iHomeManager diagnosis
status: Done
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-10T20:05:44Z'
labels:
  - ihomemanager
  - agent
milestone: m-4
dependencies: []
ordinal: 26000
requires:
  - "hands: a second unit, ideally single phase, on other firmware or with a PROD.CT"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Ingest a second iHomeManager diagnosis, which decides T-006 (iHomeManager unmapped fields) and whether 4358-4362 are U32 (#786).

*Unblocked by*: a second unit, ideally single phase, on other firmware or with a PROD.CT.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-10: Daniel J's unit on P023 (#786) ingested: the same registers as P020. U32 or U16 at 4358-4362 cannot be read off a unit.
<!-- SECTION:NOTES:END -->
