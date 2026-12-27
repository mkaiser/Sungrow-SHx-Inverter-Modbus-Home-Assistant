---
id: T-286
title: Lost reads as samples
status: Ready
assignee: []
created_date: '2026-12-27T12:21:16Z'
labels:
  - capability-test
  - agent
milestone: m-0
dependencies: []
priority: medium
ordinal: 135000
workflow_history:
  - at: '2026-12-27T12:21:17Z'
    status: Ready
parent_task_id: T-313
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Keep a read that was lost from counting as a sample or a reading in the capability test's behavioural checks.

base._sample ignores _refresh's answer, and a component that did not answer keeps its last values. So: (1) effects_bracket._window counts the stale value: a 'during' window read through contention repeats 'before', delta 0, NO_EFFECT, kept as established; (2) effects_modes._heartbeat_watch keeps 'held' advancing on a stale value past EMS_HEARTBEAT_HELD_S, and CONFIRMED there is the evidence for EMS_HEARTBEAT_CONTROL and the local unlock; (3) preflight._snapshot_read stores a stale decoded value beside a fresh raw word, and _preflight judges 'running' from the last poll; (4) effects_modes forced startup says NO_EFFECT after one early state read and 1200 s of lost ones (_await_state's lost count is discarded); (5) effects_scan: NO_EFFECT needs 5 readings in the 10 s watch, none of which need lie in the 1.6 s sweep. effects_scan._tracker_window already does it right. Fix: _sample returns None for a component that did not answer, a window with too few real samples is 'did not read', and the revisions of the affected checks go up. Found in the code review of 2026-12-27, T-127 (Code review round).
<!-- SECTION:DESCRIPTION:END -->
