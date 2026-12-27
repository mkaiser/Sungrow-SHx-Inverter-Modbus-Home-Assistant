---
id: T-277
title: Managed restore by touched
status: Ready
assignee: []
created_date: '2026-12-27T11:50:22Z'
updated_date: '2026-12-27T23:59:38Z'
field_updated_at:
  content: '2026-12-27T23:59:38.437Z'
labels:
  - wallbox
  - agent
milestone: m-0
dependencies: []
parent_task_id: T-313
priority: medium
ordinal: 133000
workflow_history:
  - at: '2026-12-27T11:50:22Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide whether the managed wallbox test's restore writes every touched word back unconditionally instead of only where the block reads differently.

wallbox/managed_test.py _restore_once writes a word back only if the 33540 block reads another value; snapshot['touched'] decides only whether a restore runs. The module's docstring says a readback through a WiNet-S can be stale, and the wiki's capability-test-restore page says the inverter's restore always writes through a dongle, because a landed write once read as already original. Scenario: a user-current write lands and loses its answer, the restore reads a stale 160 and writes nothing, the car charges, the snapshot is dropped with 6 A in the house. Whether a dongle caches this block is unmeasured. Found in the code review of 2026-12-27, T-127 (Code review round).

Options:
(a) Write every address in touched back, in the existing order, then read (the reviewer's and my recommendation; USER_CURRENT is touched only in user-defined mode, so no extra mode flips).
(b) Keep read-before-write, and record on the wiki, with a measurement, that the block is not cached.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Decided by the maintainer on 2026-12-27. (a): _restore_once writes every address in snapshot['touched'] back unconditionally, in the existing order (user current first, in user-defined mode; then mode, MODE_SETTLE; then charging), then reads the block to verify. A stale readback through a WiNet-S can then no longer suppress a write.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-28 02:50 CET: implemented as decided, with a test that fails on the old code path; wiki updated; gate running over T-287 (Restart after failed run), T-277 (Managed restore by touched) and T-278 (Wallbox fallback step) together.

2026-12-28 03:10 CET: make check green (14959 passed); done.
<!-- SECTION:NOTES:END -->
