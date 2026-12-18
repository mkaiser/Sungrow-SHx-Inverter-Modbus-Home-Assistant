---
id: T-030
title: T-series energy counters
status: Hands
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-18T21:49:39Z'
labels:
  - inverter
  - agent
milestone: m-4
dependencies: []
priority: medium
ordinal: 8000
requires:
  - "hands: a second T diagnosis, ideally on a cable"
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

2026-12-18 22:49 CET (save): settled without a register change: the export and output counters are separate on three SH-T units (P067, P071); they read equal on ra1k-0's and jm493's, both behind WiNet-S P032. Written on the device-sh-t wiki page. Then archive. Uncommitted in the git worktree /tmp/tmp.cr9rdGc0yb/wt (branch audit-tasks, on 392243c); the gate runs there since 22:46, log /tmp/tmp.cr9rdGc0yb/gate.out (again: PYTHONPATH=$PWD/src:$PWD make check). Next, once green: commit with commit.py, --blob for files other sessions have open, and carry the change into the shared tree.
<!-- SECTION:NOTES:END -->
