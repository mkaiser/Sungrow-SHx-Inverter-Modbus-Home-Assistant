---
id: T-303
title: Entity platform repetition
status: Done
assignee: []
created_date: '2026-12-27T12:57:38Z'
updated_date: '2026-12-28T06:15:31Z'
field_updated_at:
  status: '2026-12-28T06:15:31.483Z'
  content: '2026-12-28T06:15:31.483Z'
labels:
  - integration
  - agent
milestone: m-0
dependencies: []
parent_task_id: T-313
priority: low
ordinal: 162000
workflow_history:
  - at: '2026-12-27T12:57:39Z'
    status: Ready
  - at: '2026-12-28T06:15:31Z'
    from: Ready
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Repetition in the entity platforms. Found in the code review of 2026-12-27, T-127 (Code review round), by reading; nothing was run unless said.
- entry.data.get(CONF_MODE, MODE_DEVICES) == MODE_DIAGNOSTICS is spelled out in sensor.py, switch.py, select.py and button.py: a property on SungrowRuntimeData.
- The diagnosis sensor trio is built three times in sensor.py, Start and Stop three times in button.py.
- number.py's HEARTBEAT_MODES = (3, 4) is a hand-kept copy of the EMS mode codes; derived has EXTERNAL_EMS = 3 and no constant for VPP, the 4 lives only in the generated select descriptions.
- grid_import_limit.yaml's id pattern has no behavioural test (no legacy id matches it), and the blueprint test of the YAML package's state text runs on device-scoped ids, not on a claimed sensor.sungrow_inverter_state.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-28 07:15 CET: done. Gate exit 0, 15148 passed, 1 skipped. coordinator.diagnostics_only(entry) at the seven sites (a function, since the runtime data holds no entry); the sensor trio and Start/Stop built once each; derived.VPP = 4 beside EXTERNAL_EMS; blueprint tests for the grid import limit's id pattern (four ids, the same-named reading beside it, one number of another name) and for the negative-price restart on a claimed sensor.sungrow_inverter_state and its second slot.
<!-- SECTION:NOTES:END -->
