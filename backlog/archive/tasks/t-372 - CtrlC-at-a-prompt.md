---
id: T-372
title: Ctrl+C at a prompt
status: WIP
assignee:
  - '@build-t372'
created_date: '2027-01-01T05:19:52Z'
updated_date: '2027-01-01T11:49:38Z'
field_updated_at:
  status: '2027-01-01T11:30:16.087Z'
  assignee: '2027-01-01T11:30:16.087Z'
  content: '2027-01-01T11:49:38.844Z'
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
  - at: '2027-01-01T11:30:16Z'
    from: Ready
    status: WIP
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

2027-01-01 12:55 CET: built. probe_asking.prompt swaps signal.default_int_handler in around input() and puts the run's handler back in a finally (plain input() off the main thread); all five prompts go through it: probe_asking._ask (every diagnosis question), sungrow_capability_test._ask_restart (Ctrl+C or EOF now returns None, and _run returns CANCELLED: 'Cancelled. Nothing was written to the inverter.', 'nothing ran -- cancelled before anything was written') and _ready (its except KeyboardInterrupt is live now), both wallbox scripts' _ready (Ctrl+C or EOF is a no, so the caller's 'Cancelled. Nothing was written.' path). Checked again: every prompt comes before its run's first write; in the diagnosis a second device's questions come after the first device's capability test has returned with its restore done, so no restore is owed there either. Tests: tests/test_probe_interrupt.py, real SIGINT from a fake input() under probe.run, for the helper and each prompt, the wallbox test's whole run included; 6 fail with the helper reduced to plain input(). Gate: make check stopped at mypy on another builder's uncommitted src/sungrow_modbus/capability_test/effects.py; make test 16620 passed, 1 failed (tests/test_capability_test_restore.py, T-374 (Store failure label)'s uncommitted work), none of mine. Reaches users when the diagnosis pin moves. Windows is checked with T-319 (Ctrl+C on Windows), which now names the prompt too. Archived.
<!-- SECTION:NOTES:END -->
