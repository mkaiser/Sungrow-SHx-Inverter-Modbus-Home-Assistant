---
id: T-236
title: Settings changed mid-test
status: Decision
assignee: []
created_date: '2026-12-21T14:30:36Z'
labels:
  - capability-test
  - agent
milestone: m-1
dependencies: []
priority: medium
ordinal: 99000
workflow_history:
  - at: '2026-12-21T14:30:37Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide whether the capability test's restore over a cable leaves alone, and names, a setting the run never wrote and someone else changed meanwhile.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-21 CET: found in peter-sm's twenty-fifth reading (.wiki/wiki/sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-23-summary.md): a run that wrote no charging window put `forced_charging_end_1_hour` back to 24, most likely over the owner's automation, which acts on the hour. `_restore_field` (src/sungrow_modbus/capability_test/restore.py) leaves untouched fields alone only through a dongle; over a cable every field that differs from the snapshot is written, and the report says only "restored".

Options: (a) recommended: over a cable too, a field not in `Snapshot.touched` is read, not written, and one that differs is named in the report as changed by someone else during the run; `touched` is flushed before each write, so nothing the run did is left out; a snapshot without `touched` restores everything as today. (b) keep restoring everything, and name in the report what the run had not written. The maintainer decides, because the restore is a hard constraint.
<!-- SECTION:NOTES:END -->
