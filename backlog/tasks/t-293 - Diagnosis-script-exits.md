---
id: T-293
title: Diagnosis script exits
status: Ready
assignee: []
created_date: '2026-12-27T12:21:20Z'
labels:
  - diagnosis
  - agent
milestone: m-0
dependencies: []
priority: low
ordinal: 152000
workflow_history:
  - at: '2026-12-27T12:21:20Z'
    status: Ready
parent_task_id: T-313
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
