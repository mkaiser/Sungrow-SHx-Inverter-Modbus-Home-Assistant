---
id: T-110
title: Unknown-transport runs
status: Ready
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-01T09:06:00Z'
labels:
  - capability-test
  - agent
milestone: m-0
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

2026-12-01: decided by the maintainer: fold it in, readback discounted. A run whose transport is unknown (direct_connection None) never wipes the ledger: fold_key treats an unknown transport as compatible with either, the run is kept in whatever ledger exists, its behavioural checks count, and its readback rows are read the way a dongle's are (UNCHANGED -> INCONCLUSIVE, ledger._through_dongle), so nothing it read back establishes a scale.
<!-- SECTION:NOTES:END -->
