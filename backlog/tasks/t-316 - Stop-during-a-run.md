---
id: T-316
title: Stop during a run
status: Done
assignee: []
created_date: '2026-12-27T23:06:12Z'
updated_date: '2027-01-01T13:13:14Z'
field_updated_at:
  status: '2027-01-01T13:13:14.034Z'
  content: '2027-01-01T13:13:14.034Z'
labels:
  - capability-test
  - agent-live
milestone: m-4
dependencies: []
priority: low
ordinal: 171000
workflow_history:
  - at: '2026-12-27T23:06:12Z'
    status: Ready
  - at: '2027-01-01T13:13:14Z'
    from: Go
    status: Done
requires:
  - "go: a time slot at the maintainer's SH10RT with the dev instance"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Watch a stop of Home Assistant during a capability test's part B on real hardware: what the restore gets done in the 20 s core gives shutdown jobs, and that the repair names the rest at the next start.

T-294 (Restore under closed link) built it from core's source (write_owner.async_test_owns_writes, the shutdown job; .wiki/wiki/concepts/capability-test-restore.md); a test covers the reload, nothing covers the stop.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2027-01-01 14:13 CET: two stops of Home Assistant at the maintainer's SH10RT, each 12 s into the forced charge. The first put nothing back in core's 20 s, because the check's watch ran on; the house stayed on a 1250 W forced charge for about 2 minutes until the repair at the next start put all of it back (4.6 s). Fixed: every wait inside a check ends on a stop, in both engines, and the check gives no verdict and counts as no try. The second stop was over in 2.8 s with every setting back and no snapshot left. Tests: test_capability_test_stop.py (fails on the old code), test_documented_capability_test.py. Not tried on hardware: a stop during an SG's, an iHomeManager's or a wallbox's run.
<!-- SECTION:NOTES:END -->
