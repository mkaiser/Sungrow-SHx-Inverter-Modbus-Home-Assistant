---
id: T-040
title: Wallbox unit identity
status: Dependency
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-06T01:54:11Z'
labels:
  - wallbox
  - agent
  - privacy
milestone: m-4
dependencies:
  - T-161
ordinal: 22000
requires:
  - "hands: a terminal diagnosis carrying those blocks from a second wallbox"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Settle whether 21211-21214 identify the unit, from a second wallbox's diagnosis.

*Unblocked by*: T-161 (Masked block stand-ins), plus a terminal diagnosis carrying those blocks.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
The plan is shared: [Wallbox plan](../docs/doc-001%20-%20Wallbox-plan.md), section 6.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-06 02:58 CET: the masking need, repo work, is now T-161 (Masked block stand-ins) and a dependency (42f5d68); only the second wallbox's terminal diagnosis stays a requires: entry. Next: T-161 (Masked block stand-ins).
<!-- SECTION:NOTES:END -->
