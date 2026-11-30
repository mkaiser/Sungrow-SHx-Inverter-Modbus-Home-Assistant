---
id: T-110
title: Unknown-transport runs
status: Blocked
assignee: []
created_date: '2026-11-30T15:30:00Z'
labels:
  - capability-test
  - agent
milestone: m-1
dependencies: []
ordinal: 4000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Should a capability test run whose transport is unknown be kept?
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
**Kept capability test runs whose transport is unknown**

`ledger.fold_key` keys a run with `direct_connection` None as a dongle run, so on a cable house one such run wipes
up to 30 days of kept cable runs.

Proposed: `async_ledger_add` treats an unsettled run like a dry run, kept only for its own document, at the price
of auto repeat asking again. Open for the maintainer.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
- 2026-11-28: moved here from `Todo.md`'s entry; nothing started.
<!-- SECTION:NOTES:END -->
