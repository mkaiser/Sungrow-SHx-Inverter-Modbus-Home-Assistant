---
id: T-135
title: One restore shield
status: Ready
assignee: []
created_date: '2026-12-01T05:40:00Z'
labels:
  - capability-test
  - agent
milestone: m-4
dependencies: []
ordinal: 41000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Share the cancellation shield that keeps a restore running, now written out four times.

Found by T-127 (Code review round), unit Capability test: judging it. The same loop -- run the restore as its own task, absorb every cancellation until it is done, then pass the cancellation on -- is `_shielded` in capability_test/engine.py (returns the result) and capability_test/documented.py (returns None), and again in wallbox/capability_test.py and wallbox/managed_test.py (named in .wiki/wiki/concepts/capability-test-restore.md). It is the hard constraint's mechanism (the restore is never cut short), so four copies are four places for it to drift.

Plan: one helper in the library core (a module the wallbox and both engines may import without pulling the hybrid map), returning the awaited result and taking the logger line's device name; the four callers use it; the restore page names the one place. The existing cancellation tests (tests/test_capability_test.py, tests/test_documented_capability_test.py, the wallbox ones) stay as they are and must pass unchanged.
<!-- SECTION:DESCRIPTION:END -->
