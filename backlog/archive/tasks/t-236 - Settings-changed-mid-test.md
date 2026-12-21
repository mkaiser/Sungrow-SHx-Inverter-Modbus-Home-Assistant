---
id: T-236
title: Settings changed mid-test
status: Done
assignee:
  - '@claude'
created_date: '2026-12-21T14:30:36Z'
updated_date: '2026-12-21T16:02:39Z'
field_updated_at:
  status: '2026-12-21T16:02:39.423Z'
  assignee: '2026-12-21T15:48:28.230Z'
  content: '2026-12-21T15:56:54.296Z'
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
  - at: '2026-12-21T15:48:28Z'
    from: Decision
    status: WIP
  - at: '2026-12-21T16:02:39Z'
    from: WIP
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide whether the capability test's restore over a cable leaves alone, and names, a setting the run never wrote and someone else changed meanwhile.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-21 CET: found in peter-sm's twenty-fifth reading (.wiki/wiki/sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-23-summary.md): a run that wrote no charging window put `forced_charging_end_1_hour` back to 24, most likely over one of the owner's automations (not measured; the run lasted from about 14:49 to 14:59 local time). `_restore_field` (src/sungrow_modbus/capability_test/restore.py) leaves untouched fields alone only through a dongle; over a cable every field that differs from the snapshot is written, and the report says only "restored".

Options: (a) recommended: over a cable too, a field not in `Snapshot.touched` is read, not written, and one that differs is named in the report as changed by someone else during the run; `touched` is flushed before each write, so nothing the run did is left out; a snapshot without `touched` restores everything as today. (b) keep restoring everything, and name in the report what the run had not written. The maintainer decides, because the restore is a hard constraint.

2026-12-21 15:56 CET: the maintainer has been asked whether to take option (a), no answer so far; no code changed. Next once decided: `_restore_field` in restore.py, with a test for a field changed by someone else over a cable.

2026-12-21 CET: discussed with the maintainer, who has been asked for A or B; no code changed. An unwritten setting that differs was changed by someone else or by the inverter as a side effect of the run's writes; the registers do not say which. A: leave it and name it in the report (recommended; the dongle restore and the narrowed repair snapshot already do so); B: put it back and name it. peter-sm's next run (ended 14:53 UTC, same checks) left forced_charging_end_1_hour alone, which points to someone else; the wiki holds no side effect on a snapshotted register. For A: `_restore_field` in restore.py, over a cable too, with `touched` None restoring everything; the ledger's fold (ledger.py, restored_already_original) counts a row with 0 attempts as unchanged, so such a row needs to stay listed; the CLI report's 'What is still changed' section names it. Resume: the maintainer's answer.

2026-12-21 17:10 CET: decided by the maintainer: A. Built: `_untouched` in restore.py, `RestoreResult.changed_elsewhere`, listed by the ledger's fold, noted in the report; the restart check no longer blames itself for such a setting. Every write of a run goes through `_touch` first (audited). Tests in test_capability_test_restore.py. Not released.
<!-- SECTION:NOTES:END -->
