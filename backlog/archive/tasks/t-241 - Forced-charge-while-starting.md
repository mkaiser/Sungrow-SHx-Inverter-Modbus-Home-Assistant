---
id: T-241
title: Forced charge while starting
status: Done
assignee: []
created_date: '2026-12-21T20:02:33Z'
updated_date: '2026-12-21T21:32:26Z'
field_updated_at:
  status: '2026-12-21T20:32:27.123Z'
  content: '2026-12-21T21:32:26.537Z'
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
  - at: '2026-12-21T20:32:27Z'
    from: Decision
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Do not record 'nothing happened' for a forced charge when the inverter was not running at the time.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-21 CET: found in peter-sm's twenty-eighth reading (.wiki/wiki/sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-26-summary.md): a run begun minutes after a firmware update held a 1250 W forced charge, saw 0 W, and found the inverter in Starting at its end. It filed NO_EFFECT, which counts as established and is never asked again, and the feature list lost the confirmation from `.95.14`. The pre-flight (`_guards` in src/sungrow_modbus/capability_test/preflight.py) reads the running state once, before the run.

Proposed: before a forced charge or discharge returns NO_EFFECT (src/sungrow_modbus/capability_test/effects_bracket.py, beside the read-back of 13050 and 13051), read the running state; one that is not running, or not readable, makes it INCONCLUSIVE, naming the state. Raise the forced charge and forced discharge revisions (coverage.py), so this house is asked again. Related: T-235 (Slow forced charge).

2026-12-21 21:20 CET: built, by the maintainer's go: `_bracket` (effects_bracket.py) reads 13000 at the end of a forced command's window; `NO_EFFECT` without a running state becomes `INCONCLUSIVE`. Revisions: forced charge 4, forced discharge 5. Tests in tests/test_capability_test_judging.py. Not released. What a running inverter that is still settling does is not covered: the state was Derating Running at that run's start.

2026-12-21 21:26 CET: the fix, the Version 1 column in doc/firmware_support.md and the wiki pages on `.95.15` are uncommitted while `make test` runs (/tmp/i5.log); quick and backlog-check are green. Next: commit once it passes, no push.

2026-12-21 22:32 CET: released in 0.1.87.
<!-- SECTION:NOTES:END -->
