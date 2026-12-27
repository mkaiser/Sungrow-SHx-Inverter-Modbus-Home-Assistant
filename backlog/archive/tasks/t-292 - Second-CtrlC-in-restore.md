---
id: T-292
title: Second Ctrl+C in restore
status: Ready
assignee: []
created_date: '2026-12-27T12:21:19Z'
updated_date: '2026-12-28T00:20:08Z'
field_updated_at:
  content: '2026-12-28T00:20:08.110Z'
labels:
  - diagnosis
  - agent
milestone: m-0
dependencies: []
parent_task_id: T-313
priority: medium
ordinal: 148000
workflow_history:
  - at: '2026-12-27T12:21:20Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide whether a second Ctrl+C may cut the diagnosis scripts' restore short.

asyncio.Runner cancels the main task on the first SIGINT, which shield.shielded absorbs, and raises KeyboardInterrupt inside the loop on the second, which no shield absorbs (probe.py's run, the two wallbox scripts). Today that is exit 5 with the snapshot kept, so nothing is hidden, but 'never skipped' does not hold from a terminal. Related: after one Ctrl+C whose shielded restore fully succeeded, the CancelledError discards the restore's result, the snapshot is not removed, and the exit is 5 with a --restore instruction: a false alarm. Found in the code review of 2026-12-27, T-127 (Code review round).

Options:
(a) A SIGINT handler for the run that cancels once and afterwards only prints 'restoring, wait'; the restore's result decides the exit code and the snapshot.
(b) Accept it and say so on the capability-test-restore page.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Decided by the maintainer on 2026-12-27. (a). A plain signal.signal(SIGINT, ...) handler for the run in probe.py's run and the two wallbox scripts, not loop.add_signal_handler: the diagnosis runs on Windows too (diagnosis.cmd, diagnosis.ps1), where asyncio has none. The first Ctrl+C cancels the run once; every later one only prints 'restoring, please wait'. The restore's own result decides the exit code and whether the snapshot is removed, so a first Ctrl+C whose shielded restore succeeded no longer ends in exit 5 with a --restore instruction. A kill from outside leaves the snapshot, as today; the capability-test-restore wiki page says so.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-28 01:06 CET: design noted in T-313 (Fable review follow-up)'s log of this time; nothing edited yet.

2026-12-28 01:14 CET: implemented: probe.run (signal.signal handler set inside the coroutine, first Ctrl+C cancels once, later ones os.write 'restoring, please wait'; ends in KeyboardInterrupt), probe.interrupted around each script's async_run and --restore (the two unshielded --restore calls now go through shield.shielded); the wallbox scripts use probe.run. Tests with real SIGINT: tests/test_probe_interrupt.py. Not proven: Windows (signal.signal there is documented to work with asyncio's wakeup fd; no Windows run was made). Gate running.

2026-12-28 01:20 CET: make check green (14974 passed); done. Windows left to T-319 (Ctrl+C on Windows).
<!-- SECTION:NOTES:END -->
