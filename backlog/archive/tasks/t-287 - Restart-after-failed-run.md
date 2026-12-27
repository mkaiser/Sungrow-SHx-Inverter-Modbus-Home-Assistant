---
id: T-287
title: Restart after failed run
status: Ready
assignee: []
created_date: '2026-12-27T12:21:17Z'
updated_date: '2026-12-27T23:59:37Z'
field_updated_at:
  content: '2026-12-27T23:59:37.682Z'
labels:
  - capability-test
  - agent
milestone: m-0
dependencies: []
parent_task_id: T-313
priority: medium
ordinal: 143000
workflow_history:
  - at: '2026-12-27T12:21:17Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide whether a run that ended on a lost link still goes on to the restart check.

engine.py: a run that ended in except (ModbusError, TimeoutError, OSError) (code 1, conditions['failed']) still calls _restart() when options.restart is set; only 'refused' is excluded. So an inverter is stopped on purpose over a link that has just failed the run; if the link drops again after the stop word it stays stopped until the link returns, exit 5 after 15 minutes. Found in the code review of 2026-12-27, T-127 (Code review round).

Options:
(a) Skip the restart with a note when 'failed' is in the conditions (the reviewer's and my recommendation).
(b) Keep it, because _restart needs a running state read first, and write that down.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Decided by the maintainer on 2026-12-27. (a): engine.py skips the restart when 'failed' is in the conditions, with the note 'no restart: the run ended on a lost link'. A test for it.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-28 02:50 CET: implemented as decided, with a test that fails on the old code path; wiki updated; gate running over T-287 (Restart after failed run), T-277 (Managed restore by touched) and T-278 (Wallbox fallback step) together.

2026-12-28 03:10 CET: make check green (14959 passed); done.
<!-- SECTION:NOTES:END -->
