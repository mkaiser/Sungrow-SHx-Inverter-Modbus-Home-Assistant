---
id: T-295
title: Simulator runs from HA
status: Decision
assignee: []
created_date: '2026-12-27T12:46:12Z'
labels:
  - capability-test
  - agent
milestone: m-1
dependencies: []
priority: medium
ordinal: 151000
workflow_history:
  - at: '2026-12-27T12:46:15Z'
    status: Ready
parent_task_id: T-313
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide how a capability test run from Home Assistant against the dev simulator is kept from counting as evidence.

custom_components/sungrow_modbus/capability_test.py builds Options without 'simulated' (only a comment mentions a simulator). A run from Home Assistant against the simulator lands in the ledger unstamped, can unlock controls (capability_test/unlock.py checks conditions.simulated, which is never set here) and is offered for download; the documented and wallbox ledgers have no simulator notion at all. The rule 'a simulator cannot produce a finding' holds only for the script. Found in the code review of 2026-12-27, T-127 (Code review round).

Options:
(a) Detect the simulator by its identity and stamp the run.
(b) A dev-only option or environment switch that stamps it.
Either way the comment and doc/architecture.md's sentence are corrected.
<!-- SECTION:DESCRIPTION:END -->
