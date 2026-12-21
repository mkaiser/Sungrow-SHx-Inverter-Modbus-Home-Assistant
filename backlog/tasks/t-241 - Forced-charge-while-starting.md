---
id: T-241
title: Forced charge while starting
status: Decision
assignee: []
created_date: '2026-12-21T20:02:33Z'
labels:
  - capability-test
  - agent
milestone: m-1
dependencies: []
priority: medium
ordinal: 104000
workflow_history:
  - at: '2026-12-21T20:02:33Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Do not record 'nothing happened' for a forced charge when the inverter was not running at the time.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-21 CET: found in peter-sm's twenty-eighth reading (.wiki/wiki/sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-26-summary.md): a run begun minutes after a firmware update held a 1250 W forced charge, saw 0 W, and found the inverter in Starting at its end. It filed NO_EFFECT, which counts as established and is never asked again, and the feature list lost the confirmation from `.95.14`. The pre-flight (`_guards` in src/sungrow_modbus/capability_test/preflight.py) reads the running state once, before the run.

Proposed: before a forced charge or discharge returns NO_EFFECT (src/sungrow_modbus/capability_test/effects_bracket.py, beside the read-back of 13050 and 13051), read the running state; one that is not running, or not readable, makes it INCONCLUSIVE, naming the state. Raise the forced charge and forced discharge revisions (coverage.py), so this house is asked again. Related: T-235 (Slow forced charge).
<!-- SECTION:NOTES:END -->
