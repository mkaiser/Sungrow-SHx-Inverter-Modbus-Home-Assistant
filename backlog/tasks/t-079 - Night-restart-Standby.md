---
id: T-079
title: Night restart Standby
status: Verify
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-13T14:15:19Z'
labels:
  - capability-test
  - agent
milestone: m-4
dependencies: []
priority: medium
ordinal: 2000
requires:
  - "event: a night capability test with an almost empty battery on the next release (peter-sm)"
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

2026-12-10 10:47 CET: decided by the maintainer (no restart where nothing can come back; no dropped link where no poll was refused) and built. The condition is not the one proposed: two dark restarts at peter-sm came back at 0.0 % and 1.4 %, so an empty pack alone does not stop a restart. In the failing run the first poll after the stop read Standby after 2 ms where every other took 2 s: the inverter was asleep before the stop. So `_restart` reads the running state first and leaves the restart out unless it runs. A restart still not running at the deadline stays outcome 5, its result naming the last state read. Open for the maintainer: whether Standby at the deadline should stay outcome 5 (proposed: yes). Live check: the next night run at peter-sm with a nearly empty pack.

2026-12-10 11:27 CET: decided by the maintainer: Standby at the deadline stays outcome 5. Found and built with it: in Home Assistant a run whose settings were all back and whose inverter was not seen running dropped its leftover and raised no repair (only the report said 5, and auto repeat went on). It now keeps the stop, raises capability_test_left_stopped and ends auto repeat; the repair clears itself once a poll reads a running state (`async_watch_stopped`). Live check as before, at peter-sm.
<!-- SECTION:NOTES:END -->
