---
id: T-135
title: One restore shield
status: Done
assignee:
  - '@claude'
created_date: '2026-12-01T05:40:00Z'
updated_date: '2026-12-01T07:43:00Z'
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

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-01 08:43 CET: done. src/sungrow_modbus/shield.py shielded(coro, name); engine, documented, wallbox capability test and managed test await their restores through it; the four _shielded methods are gone; tests/test_capability_test.py's cancellation test drives the helper; the restore page names the one place.
<!-- SECTION:NOTES:END -->
