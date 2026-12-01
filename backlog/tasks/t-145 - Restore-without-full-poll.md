---
id: T-145
title: Restore without full poll
status: Ready
assignee: []
created_date: '2026-12-01T07:00:00Z'
updated_date: '2026-12-01T09:45:00Z'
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
<!-- SECTION:NOTES:END -->
