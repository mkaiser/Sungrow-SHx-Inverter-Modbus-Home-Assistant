---
id: T-319
title: Ctrl+C on Windows
status: Hands
assignee: []
created_date: '2026-12-28T00:19:56Z'
labels:
  - diagnosis
  - person
milestone: m-4
dependencies: []
priority: low
ordinal: 176000
requires:
  - "hands: a Windows host with the diagnosis and a terminal"
workflow_history:
  - at: '2026-12-28T00:19:57Z'
    status: Hands
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
See on Windows that Ctrl+C during a capability test from a terminal lets the restore finish.

T-292 (Second Ctrl+C in restore) made the diagnosis scripts' runner (run in device-diagnosis/scripts/python/probe.py) install a plain signal.signal(SIGINT) handler: the first Ctrl+C cancels the run once, every later one only prints 'restoring, please wait'. Proven on Linux with real signals (tests/test_probe_interrupt.py, skipped on Windows). On Windows the handler runs only when the event loop wakes; asyncio's proactor loop sets a wakeup fd for that, by Python's documentation, and no run was made.

To do, on a Windows host with diagnosis.cmd or diagnosis.ps1 against the simulator or a device: start a capability test with leave, press Ctrl+C twice during a check. Expected: 'restoring, please wait' on the second, the restore's lines, 'Interrupted. Nothing is left changed.' and no snapshot left where everything went back.
<!-- SECTION:DESCRIPTION:END -->
