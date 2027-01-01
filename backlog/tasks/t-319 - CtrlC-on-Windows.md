---
id: T-319
title: Ctrl+C on Windows
status: Hands
assignee: []
created_date: '2026-12-28T00:19:56Z'
updated_date: '2027-01-01T11:45:19Z'
field_updated_at:
  content: '2027-01-01T11:45:19.807Z'
labels:
  - diagnosis
  - person
milestone: m-4
dependencies: []
priority: low
ordinal: 176000
workflow_history:
  - at: '2026-12-28T00:19:57Z'
    status: Hands
requires:
  - "hands: a Windows host with the diagnosis and a terminal"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
See on Windows that Ctrl+C during a capability test from a terminal lets the restore finish.

T-292 (Second Ctrl+C in restore) made the diagnosis scripts' runner (run in device-diagnosis/scripts/python/probe.py) install a plain signal.signal(SIGINT) handler: the first Ctrl+C cancels the run once, every later one only prints 'restoring, please wait'. Proven on Linux with real signals (tests/test_probe_interrupt.py, skipped on Windows). On Windows the handler runs only when the event loop wakes; asyncio's proactor loop sets a wakeup fd for that, by Python's documentation, and no run was made.

To do, on a Windows host with diagnosis.cmd or diagnosis.ps1 against the simulator or a device: start a capability test with leave, press Ctrl+C twice during a check. Expected: 'restoring, please wait' on the second, the restore's lines, 'Interrupted. Nothing is left changed.' and no snapshot left where everything went back.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2027-01-01 12:50 CET: T-372 (Ctrl+C at a prompt) swapped Python's own SIGINT handler in around every prompt of the scripts (probe_asking.prompt). On the same Windows run, also press Ctrl+C at 'Press Enter to start testing, or Ctrl+C to cancel.': expected at once, without Enter, 'Cancelled. Nothing was written to the inverter.' and 'nothing ran -- cancelled before anything was written', never 'restoring, please wait'. Windows may raise EOFError there first; both are caught.
<!-- SECTION:NOTES:END -->
