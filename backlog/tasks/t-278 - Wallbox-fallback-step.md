---
id: T-278
title: Wallbox fallback step
status: Decision
assignee: []
created_date: '2026-12-27T11:50:22Z'
labels:
  - wallbox
  - agent
milestone: m-1
dependencies: []
priority: medium
ordinal: 134000
workflow_history:
  - at: '2026-12-27T11:50:22Z'
    status: Ready
parent_task_id: T-313
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide how the standalone wallbox test's fallback step (75 s of silence) is judged and restored.

wallbox/capability_test.py _fallback records CONFIRMED whatever is read afterwards, a car that stopped charging included, so the ledger never asks again. And the restore covers only snapshot['touched']: with the current and follow checks off, neither the output current nor start/stop is touched, so a setting that reads differently after the silence (setting_after_word is recorded, not compared) or a car left stopped is not put back and not watched, and the run ends with code 0. What a wallbox does to 21203 or the session on fallback is unmeasured. Found in the code review of 2026-12-27, T-127 (Code review round).

Options:
(a) Touch the output current before the silence so the ordinary restore applies; INCONCLUSIVE with code 3 when the car is not charging afterwards, and the car-back watch runs.
(b) Record it as a measurement under a verdict of its own that does not rank as answered.
<!-- SECTION:DESCRIPTION:END -->
