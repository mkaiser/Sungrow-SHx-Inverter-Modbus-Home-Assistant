---
id: T-287
title: Restart after failed run
status: Decision
assignee: []
created_date: '2026-12-27T12:21:17Z'
labels:
  - capability-test
  - agent
milestone: m-1
dependencies: []
priority: medium
ordinal: 143000
workflow_history:
  - at: '2026-12-27T12:21:17Z'
    status: Ready
parent_task_id: T-313
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide whether a run that ended on a lost link still goes on to the restart check.

engine.py: a run that ended in except (ModbusError, TimeoutError, OSError) (code 1, conditions['failed']) still calls _restart() when options.restart is set; only 'refused' is excluded. So an inverter is stopped on purpose over a link that has just failed the run; if the link drops again after the stop word it stays stopped until the link returns, exit 5 after 15 minutes. Found in the code review of 2026-12-27, T-127 (Code review round).

Options:
(a) Skip the restart with a note when 'failed' is in the conditions (the reviewer's and my recommendation).
(b) Keep it, because _restart needs a running state read first, and write that down.
<!-- SECTION:DESCRIPTION:END -->
