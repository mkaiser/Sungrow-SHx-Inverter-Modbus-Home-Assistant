---
id: T-292
title: Second Ctrl+C in restore
status: Decision
assignee: []
created_date: '2026-12-27T12:21:19Z'
labels:
  - diagnosis
  - agent
milestone: m-1
dependencies: []
priority: medium
ordinal: 148000
workflow_history:
  - at: '2026-12-27T12:21:20Z'
    status: Ready
parent_task_id: T-313
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide whether a second Ctrl+C may cut the diagnosis scripts' restore short.

asyncio.Runner cancels the main task on the first SIGINT, which shield.shielded absorbs, and raises KeyboardInterrupt inside the loop on the second, which no shield absorbs (probe.py's run, the two wallbox scripts). Today that is exit 5 with the snapshot kept, so nothing is hidden, but 'never skipped' does not hold from a terminal. Related: after one Ctrl+C whose shielded restore fully succeeded, the CancelledError discards the restore's result, the snapshot is not removed, and the exit is 5 with a --restore instruction: a false alarm. Found in the code review of 2026-12-27, T-127 (Code review round).

Options:
(a) A SIGINT handler for the run that cancels once and afterwards only prints 'restoring, wait'; the restore's result decides the exit code and the snapshot.
(b) Accept it and say so on the capability-test-restore page.
<!-- SECTION:DESCRIPTION:END -->
