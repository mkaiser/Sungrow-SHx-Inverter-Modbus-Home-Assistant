---
id: T-278
title: Wallbox fallback step
status: Ready
assignee: []
created_date: '2026-12-27T11:50:22Z'
updated_date: '2026-12-27T23:59:39Z'
field_updated_at:
  content: '2026-12-27T23:59:39.177Z'
labels:
  - wallbox
  - agent
milestone: m-0
dependencies: []
parent_task_id: T-313
priority: medium
ordinal: 134000
workflow_history:
  - at: '2026-12-27T11:50:22Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide how the standalone wallbox test's fallback step (75 s of silence) is judged and restored.

wallbox/capability_test.py _fallback records CONFIRMED whatever is read afterwards, a car that stopped charging included, so the ledger never asks again. And the restore covers only snapshot['touched']: with the current and follow checks off, neither the output current nor start/stop is touched, so a setting that reads differently after the silence (setting_after_word is recorded, not compared) or a car left stopped is not put back and not watched, and the run ends with code 0. What a wallbox does to 21203 or the session on fallback is unmeasured. Found in the code review of 2026-12-27, T-127 (Code review round).

Options:
(a) Touch the output current before the silence so the ordinary restore applies; INCONCLUSIVE with code 3 when the car is not charging afterwards, and the car-back watch runs.
(b) Record it as a measurement under a verdict of its own that does not rank as answered.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Decided by the maintainer on 2026-12-27. (a): before the silence the output current and start/stop are marked touched, so the ordinary restore and the car-back watch apply whatever checks ran. CONFIRMED only when the car still charges after the silence (status CHARGING, draw within tolerance) and setting_after_word equals the original; otherwise INCONCLUSIVE with code 3, so the ledger asks again.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-28 02:50 CET: implemented as decided, with a test that fails on the old code path; wiki updated; gate running over T-287 (Restart after failed run), T-277 (Managed restore by touched) and T-278 (Wallbox fallback step) together.

2026-12-28 03:10 CET: make check green (14959 passed); done.
<!-- SECTION:NOTES:END -->
