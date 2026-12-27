---
id: T-293
title: Diagnosis script exits
status: Done
assignee: []
created_date: '2026-12-27T12:21:20Z'
updated_date: '2026-12-28T05:12:57Z'
field_updated_at:
  status: '2026-12-28T05:12:57.822Z'
  content: '2026-12-28T05:12:57.822Z'
labels:
  - diagnosis
  - agent
milestone: m-0
dependencies: []
parent_task_id: T-313
priority: low
ordinal: 152000
workflow_history:
  - at: '2026-12-27T12:21:20Z'
    status: Ready
  - at: '2026-12-28T05:12:57Z'
    from: Ready
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Fix three wrong exits of the diagnosis scripts the code review found.

Found in the code review of 2026-12-27, T-127 (Code review round).
1. sungrow_capability_test.py --export-scale (optionally --enable-export-limit) writes with no snapshot file: Ctrl+C after the write or the lift of 13087 prints 'Interrupted before anything was written' and exits 1, and the probe's left_changed is lost with the cancellation; --simulated is ignored in this mode, so a simulator's answer can be merged as an export_scale block. Record that a write went out and exit 5 with a hand instruction; refuse --merge-into with --simulated.
2. CapabilityTest._restart re-raises a failed snapshot save outside the engine's try: an OSError there (full disk) ends a complete, restored run as 'exit 1: nothing ran -- could not connect' with no report and no result file; a --restore given damaged JSON ends in a traceback.
3. On Windows every printed command says ./diagnosis.sh, and shlex quoting is not valid for cmd.exe: pick the launcher name and quoting by os.name in one helper.
The scripts' repetition (516 and the TLS params three times, Reading three times, _stamp/_workspace/_ready/CANCELLED and the KeyboardInterrupt handler across the three writing scripts, asyncio.run where the inverter's uses probe.run, no snapshot removal after a successful --restore in the two wallbox scripts) is noted on T-279 (Device package duplication).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-28 06:12 CET: done, all three. 1: export_scale.async_probe announces its first write (on_write); an interrupt or lost link after it is exit 5 with what 13074 and 13087 held; --export-scale --simulated --merge-into is a usage error. 2: a failed snapshot save before the stop costs the restart only (logged with traceback, noted in the report); a damaged --restore file is a sentence and exit 5, file kept. 3: probe.launcher / quoted / joined pick the launcher name and the quoting by os.name; every printed command uses them. Gate: exit 0, 15113 passed. Not run on Windows.
<!-- SECTION:NOTES:END -->
