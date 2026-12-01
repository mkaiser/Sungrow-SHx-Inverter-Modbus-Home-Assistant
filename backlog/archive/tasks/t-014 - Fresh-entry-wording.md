---
id: T-014
title: Fresh entry wording
status: Done
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-01T10:25:00Z'
labels:
  - capability-test
  - agent
milestone: m-0
dependencies: []
ordinal: 9000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
What should a fresh entry show where no capability test has run?
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
**The wording a fresh entry shows**

Watching the readings is decoupled from auto repeat, so a fresh entry shows "0/23 established - waiting for: ..."
where it said "no runs kept", on a house that may never run a capability test. *Diagnosis: tests, clear history*
leaves the same, since it keeps the readings.

Needs: the maintainer's call, and a look at a real device page.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
- 2026-11-28: moved here from `Todo.md`'s entry; nothing started.

2026-12-01: decided by the maintainer: with no run kept, the status reads 'no capability test run yet · readings: N/M settled' (the readings' progress, not a test waiting); after the first run, the current line. In strings through the generator tables, German beside it.

2026-12-01: done. ledger.status_line says 'no capability test run yet' while no run is kept, then the readings' progress ('readings: N/M settled'); the status sensor uses the same (ledger.NO_RUN_YET). Tests: test_capability_ledger.py, test_capability_test_ha.py (the clear button's state).
<!-- SECTION:NOTES:END -->
