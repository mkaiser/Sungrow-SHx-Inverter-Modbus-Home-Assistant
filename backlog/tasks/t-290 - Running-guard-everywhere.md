---
id: T-290
title: Running guard everywhere
status: Decision
assignee: []
created_date: '2026-12-27T12:21:18Z'
updated_date: '2026-12-27T12:21:45Z'
field_updated_at:
  content: '2026-12-27T12:21:45.653Z'
labels:
  - capability-test
  - agent
milestone: m-1
dependencies: []
priority: low
ordinal: 146000
workflow_history:
  - at: '2026-12-27T12:21:19Z'
    status: Ready
parent_task_id: T-313
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide whether every behavioural check, not only the two forced ones, refuses NO_EFFECT on an inverter that was not running.

The 'only on an inverter still running' guard of T-241 (Forced charge while starting) covers the forced charge and discharge (holds is passed nowhere else). The forced-charging window ('did not start') and the site import limit ('nothing moved') can still say NO_EFFECT on an inverter that fell back to Starting mid-run; the import limit also never checks that its own forced charge took. Found in the code review of 2026-12-27, T-127 (Code review round).

Options:
(a) Pass holds, or read the running word, for these two as well.
(b) Check the running state once at the end of every bracket and turn NO_EFFECT into INCONCLUSIVE.
<!-- SECTION:DESCRIPTION:END -->
