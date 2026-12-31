---
id: T-356
title: Charge ceiling recovery wait
status: Ready
assignee: []
created_date: '2026-12-31T13:41:50Z'
labels:
  - capability-test
  - agent
milestone: m-0
dependencies: []
priority: medium
type: enhancement
ordinal: 207000
workflow_history:
  - at: '2026-12-31T13:41:51Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Give the charge ceiling check a recovery wait long enough for an MG6RL. In both of AndreSteynPersonal's extended runs (#786, anon-985102) charging stopped at the ceiling (514 W and 497 W to 0 W) and came back about a minute after the ceiling was lifted, later than the check waits (effects_bracket.py, the recovery sleep), so it read INCONCLUSIVE. Measure the wait from the two run files; a minor release (1.2.0), revision bump.
<!-- SECTION:DESCRIPTION:END -->
