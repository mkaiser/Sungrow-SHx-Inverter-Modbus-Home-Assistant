---
id: T-079
title: Night restart Standby
status: Decision
assignee: []
created_date: '2026-11-30T15:30:00Z'
labels:
  - capability-test
  - agent
milestone: m-1
dependencies: []
ordinal: 2000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
What does Standby at the capability test's deadline mean, after a night restart on an empty pack?
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
**A night restart on an empty pack reads as a house left changed**

At peter-sm the capability test stopped the inverter after dark with the pack at 1.0 % (under its 5 % minimum) and
no PV; it stayed in Standby past the deadline, as it would have anyway, and the run reported outcome 5 and "the
link dropped" with no poll refused and every setting restored
(`.wiki/wiki/sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-21-summary.md`).

Two fixes to weigh, both in `capability_test/restore.py` and the pre-flight:

1. do not restart when the pack is at its minimum with no PV (nothing can come back to Running);
2. do not call a deadline a dropped link when no poll was refused.

Outcome 5 is the hard-constraint code, so its meaning changes only with the maintainer: the open question is what
Standby at the deadline means.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
- 2026-11-28: moved here from `Todo.md`'s entry; nothing started.
<!-- SECTION:NOTES:END -->
