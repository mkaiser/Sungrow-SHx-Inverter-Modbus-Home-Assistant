---
id: T-374
title: Store failure label
status: Ready
assignee: []
created_date: '2027-01-01T05:53:40Z'
updated_date: '2027-01-01T11:26:22Z'
field_updated_at:
  content: '2027-01-01T11:26:22.951Z'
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
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Report a snapshot store failure as itself, not as a lost link, when the capability test's engine catches it.

Found by the CT running code review (2027-01-01): an OSError from the snapshot store is caught by the engine as a lost link, so the run exits 1 and says 'no restart: the run ended on a lost link'. The restore still runs, so no house is left changed; only the label and the exit reason are wrong. Steps: catch the store's error apart from the link's in the engine, say that the snapshot could not be saved, keep the exit code rules (exit 5 only for a house left changed); a test with a store raising OSError.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2027-01-01 12:26 CET: maintainer's decision: build as described: the engine catches the snapshot store's OSError apart from the link's, reports that the snapshot could not be saved, keeps exit 1 (exit 5 only for a house left changed) and the restore unconditional; a test with a store raising OSError. To build later.
<!-- SECTION:NOTES:END -->
