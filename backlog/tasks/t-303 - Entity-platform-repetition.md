---
id: T-303
title: Entity platform repetition
status: Ready
assignee: []
created_date: '2026-12-27T12:57:38Z'
labels:
  - integration
  - agent
milestone: m-0
dependencies: []
priority: low
ordinal: 162000
workflow_history:
  - at: '2026-12-27T12:57:39Z'
    status: Ready
parent_task_id: T-313
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Repetition in the entity platforms. Found in the code review of 2026-12-27, T-127 (Code review round), by reading; nothing was run unless said.
- entry.data.get(CONF_MODE, MODE_DEVICES) == MODE_DIAGNOSTICS is spelled out in sensor.py, switch.py, select.py and button.py: a property on SungrowRuntimeData.
- The diagnosis sensor trio is built three times in sensor.py, Start and Stop three times in button.py.
- number.py's HEARTBEAT_MODES = (3, 4) is a hand-kept copy of the EMS mode codes; derived has EXTERNAL_EMS = 3 and no constant for VPP, the 4 lives only in the generated select descriptions.
- grid_import_limit.yaml's id pattern has no behavioural test (no legacy id matches it), and the blueprint test of the YAML package's state text runs on device-scoped ids, not on a claimed sensor.sungrow_inverter_state.
<!-- SECTION:DESCRIPTION:END -->
