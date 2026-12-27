---
id: T-295
title: Simulator runs from HA
status: Done
assignee: []
created_date: '2026-12-27T12:46:12Z'
updated_date: '2026-12-28T01:46:52Z'
field_updated_at:
  content: '2026-12-28T01:46:52.846Z'
  status: '2026-12-28T01:46:52.846Z'
labels:
  - capability-test
  - agent
milestone: m-0
dependencies: []
parent_task_id: T-313
priority: medium
ordinal: 151000
workflow_history:
  - at: '2026-12-27T12:46:15Z'
    status: Ready
  - at: '2026-12-28T01:46:52Z'
    from: Ready
    status: Done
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

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Decided by the maintainer on 2026-12-27. (a), concrete. The integration stamps a run simulated (Options.simulated, conditions.simulated) when the device's serial is one of the fabricated placeholder serials the simulator seeds use, or the host is a loopback address. Both err on the safe side: a real inverter behind a loopback tunnel gets a stamped run and no unlock. The placeholder serials become a constant of the library that the simulator and the check share. The documented and wallbox ledgers get the same stamp; a stamped run is not offered as evidence and cannot unlock (capability_test/unlock.py already reads conditions.simulated). Accepted gap: a simulator started with its own --serial on another host. The comment in capability_test.py and doc/architecture.md's sentence are corrected.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-28 02:46 CET: done as decided. sungrow_modbus.simulated holds the two placeholder serials and the loopback test; the three drivers stamp their runs through diagnosis_settings.on_a_simulator; the documented and wallbox ledgers keep a stamped run apart from a device's, as the inverter's already did. The seed generator uses the constant; scripts/dev/screenshot.py keeps its own literal (it runs in a venv without the library) and tests/test_screenshot.py holds it to the seed. The suite's own entries carry the placeholder serial on 127.0.0.1 and stand for devices, so conftest switches the check off except for tests marked simulator. To know: a real inverter reached through a proxy add-on on 127.0.0.1 now gets no behavioural checks from Home Assistant and its kept runs start again, the accepted safe side. make check exit 0, 15022 passed.
<!-- SECTION:NOTES:END -->
