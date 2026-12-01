---
id: T-145
title: Restore without full poll
status: Done
assignee: []
created_date: '2026-12-01T07:00:00Z'
updated_date: '2026-12-01T10:31:00Z'
labels:
  - capability-test
  - agent
milestone: m-0
dependencies: []
ordinal: 51000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide how the capability test's --restore behaves when it cannot prepare.

Found by T-127 (Code review round), unit Diagnosis scripts. device-diagnosis/scripts/python/sungrow_capability_test.py runs _prepare (identity read and a full poll, about 160 s of backoff) before --restore; if that fails the exit is 1 ('could not connect') while the snapshot still says the house is changed. Options: restore from the snapshot without the full poll (it reads each register it restores anyway); or keep the poll and exit 5 whenever --restore cannot run, so the code that means a changed house is not lost.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-01: decided by the maintainer: --restore skips the full poll: it reads identity and the battery settings block (fast_holding, for soc_pair_order), then restores as now. If even that cannot reach the device it exits 5, keeps the snapshot and prints the command to repeat; 1 never stands for a house that may be changed. Only what the pinned wheel has.

2026-12-01: --restore no longer runs _prepare's full poll: _restore_run reads identity and fast_holding (the current min/max SoC soc_pair_order orders the pair by; every other control async_restore re-reads itself), with the same back-off, then restores as before. Anything that keeps the device from being reached (connect, the two reads, a lost link mid-restore) exits 5, keeps the snapshot and prints ./diagnosis.sh tests HOST --port P --unit U --restore SNAPSHOT; exit 1 is no longer reachable from --restore. Uses only what sungrow-modbus 0.1.61 has (Component.async_update, async_update_identity). Tests: tests/test_capability_test_cli.py, a restore whose identity read works never calls the full poll and puts both SoC bounds back; one whose link is lost exits 5 with the snapshot kept and the command printed (32 passed). Wiki: concepts/capability-test-restore.
<!-- SECTION:NOTES:END -->
