---
id: T-374
title: Store failure label
status: Done
assignee:
  - '@build-t374'
created_date: '2027-01-01T05:53:40Z'
updated_date: '2027-01-01T12:03:25Z'
field_updated_at:
  status: '2027-01-01T12:03:25.571Z'
  assignee: '2027-01-01T11:30:16.086Z'
  content: '2027-01-01T12:03:24.878Z'
labels:
  - capability-test
  - agent
milestone: m-0
dependencies: []
priority: low
ordinal: 223000
workflow_history:
  - at: '2027-01-01T05:53:41Z'
    status: Ready
  - at: '2027-01-01T11:30:16Z'
    from: Ready
    status: WIP
  - at: '2027-01-01T12:03:25Z'
    from: WIP
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Report a snapshot store failure as itself, not as a lost link, when the capability test's engine catches it.

Found by the CT running code review (2027-01-01): an OSError from the snapshot store is caught by the engine as a lost link, so the run exits 1 and says 'no restart: the run ended on a lost link'. The restore still runs, so no house is left changed; only the label and the exit reason are wrong. Steps: catch the store's error apart from the link's in the engine, say that the snapshot could not be saved, keep the exit code rules (exit 5 only for a house left changed); a test with a store raising OSError.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2027-01-01 12:26 CET: maintainer's decision: build as described: the engine catches the snapshot store's OSError apart from the link's, reports that the snapshot could not be saved, keeps exit 1 (exit 5 only for a house left changed) and the restore unconditional; a test with a store raising OSError. To build later.

2027-01-01 13:05 CET: built. Every save of the inverter's engine goes through a wrapper (`_reporting` in capability_test/base.py) that turns whatever the caller's store raised into SnapshotNotSaved (not an OSError, so no check's except OSError takes it for a dropped write); engine.py catches it apart from the link's errors: exit 1, conditions.snapshot_not_saved (error text without its path; the log has the path), a note, no restart, restore unconditional as before. tests/test_capability_test_store_failure.py (mid-run disk full and a store's ConnectionResetError restore everything and exit 1 without the lost-link note; a failed first save means no write; a link's own ConnectionResetError stays a lost link); 3 of 4 fail with the change reverted, the lost-link guard passes either way. Gate make check exit 0 (16628 passed, 3 skipped). Found: Home Assistant's Store swallows WriteError, so in HA a full disk does not stop the writes: T-377 (HA store swallows failure).
<!-- SECTION:NOTES:END -->
