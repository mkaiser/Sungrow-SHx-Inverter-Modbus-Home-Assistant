---
id: T-030
title: T-series energy counters
status: Hands
assignee: []
created_date: '2026-11-30T15:30:00Z'
labels:
  - inverter
  - agent
milestone: m-4
dependencies: []
requires:
  - "hands: a second T diagnosis, ideally on a cable"
ordinal: 8000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Settle the T-series energy counters.

*Unblocked by*: a second T diagnosis, ideally on a cable.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
**T-series energy counters**

One SH20T reads 13045 (daily export) as 0 while exporting, and 5003/5004-5005 duplicate the export counters.
`registers.py` changes only after a second T diagnosis, ideally on a cable, shows the same.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
- 2026-11-28: moved here from `Todo.md`'s entry; nothing started.
<!-- SECTION:NOTES:END -->
