---
id: T-372
title: Ctrl+C at a prompt
status: Ready
assignee: []
created_date: '2027-01-01T05:19:52Z'
updated_date: '2027-01-01T11:26:22Z'
field_updated_at:
  content: '2027-01-01T11:26:22.512Z'
labels:
  - diagnosis
  - agent
milestone: m-0
dependencies: []
priority: low
ordinal: 221000
workflow_history:
  - at: '2027-01-01T05:19:54Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Make Ctrl+C at a terminal question of the diagnosis scripts stop there, as it did before probe.run.

Found in the code review of the diagnosis scripts: every input() of the scripts runs inside probe.run (device-diagnosis/scripts/python/probe.py), whose SIGINT handler only schedules a cancellation of the run. input() retries its read after a handler that does not raise (PEP 475), so a Ctrl+C at a question (probe_asking._ask, sungrow_capability_test._ask_restart and _ready, both wallbox scripts' _ready) does nothing until Enter; the cancellation then lands at the next await before any write, so nothing is ever left changed. But a second Ctrl+C at that prompt prints 'restoring, please wait' over a house nothing touched, and _ready's except KeyboardInterrupt is dead code.

Proposed fix: one prompt helper in probe_asking that swaps signal.default_int_handler in around input(), so Ctrl+C raises KeyboardInterrupt at the question; route the five input() calls through it. Every prompt comes before the first write, so no restore can be skipped by it; say so in the helper. Test in tests/test_probe_interrupt.py: a fake input() that sends itself SIGINT must not return an answer under probe.run. Verify on Windows with T-319 (Ctrl+C on Windows).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2027-01-01 12:26 CET: maintainer's decision: build as proposed: one prompt helper in probe_asking that swaps signal.default_int_handler in around input(); all five prompts route through it; its docstring says every prompt comes before the first write (checked 2027-01-01: _ask_restart and _ready run before any write in sungrow_capability_test.py, the wallbox scripts' _ready likewise). Test in tests/test_probe_interrupt.py. Reaches users when the diagnosis pin moves; Windows with T-319 (Ctrl+C on Windows). To build later.
<!-- SECTION:NOTES:END -->
