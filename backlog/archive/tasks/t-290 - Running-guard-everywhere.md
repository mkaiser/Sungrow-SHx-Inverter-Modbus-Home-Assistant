---
id: T-290
title: Running guard everywhere
status: Ready
assignee: []
created_date: '2026-12-27T12:21:18Z'
updated_date: '2026-12-28T00:35:07Z'
field_updated_at:
  content: '2026-12-28T00:35:07.119Z'
labels:
  - capability-test
  - agent
milestone: m-0
dependencies: []
parent_task_id: T-313
priority: low
ordinal: 146000
workflow_history:
  - at: '2026-12-27T12:21:19Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide whether every behavioural check, not only the two forced ones, refuses NO_EFFECT on an inverter that was not running.

The 'only on an inverter still running' guard of T-241 (Forced charge while starting) covers the forced charge and discharge (holds is passed nowhere else). The forced-charging window ('did not start') and the site import limit ('nothing moved') can still say NO_EFFECT on an inverter that fell back to Starting mid-run; the import limit also never checks that its own forced charge took. Found in the code review of 2026-12-27, T-127 (Code review round).

Options:
(a) Pass holds, or read the running word, for these two as well.
(b) Check the running state once at the end of every bracket and turn NO_EFFECT into INCONCLUSIVE.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Decided by the maintainer on 2026-12-27. (b). The running state is checked once at the end of every behavioural bracket and a NO_EFFECT on an inverter not running becomes INCONCLUSIVE; the two holds= guards of T-241 (Forced charge while starting) in effects.py go where the bracket covers them. The site import limit also checks that its own forced charge took. Tests: the forced-charging window and the import limit on an inverter that fell back to Starting mid-run.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-28 01:29 CET: implemented (b): _bracket reads the running word at the end of every window, NO_EFFECT on a state that is not Running becomes INCONCLUSIVE; holds stays for the two forced checks (the command stood, the wait for power). The site import limit is not run where the battery takes less than half the accepted forced power. Not in the plan's wording, from the code's own rule (coverage.CHECK_REVISIONS: raise with any change that could change a verdict): charge ceiling, both export limits, PV cut, both windows, both start thresholds and the site import limit each one revision up, so kept runs are asked again for these. Tests for the window and the import limit on an inverter fallen back to Starting. Gate running.

2026-12-28 01:35 CET: make check green (14981 passed); done.
<!-- SECTION:NOTES:END -->
