---
id: T-333
title: Battery maximum flickers
status: Ready
assignee: []
created_date: '2026-12-29T13:05:15Z'
labels:
  - integration
  - agent
milestone: m-0
dependencies: []
priority: low
ordinal: 184000
workflow_history:
  - at: '2026-12-29T13:05:16Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Keep the maximum of the battery power settings still while the battery's voltage wobbles.

Battery max. charging power (number.py, SungrowNumber.native_max_value -> _battery_maximum) takes its maximum from the battery's live current limit and voltage (sungrow_modbus.battery.ceiling), so it moves by a few watts with most readings. Home Assistant counts each move as a change of the entity's capabilities, and after 100 in an hour logs once that the entity 'is updating its capabilities too often, please create a bug report' (helpers/entity.py, CAPABILITIES_UPDATE_LIMIT). Harmless, but it asks owners to report a bug. 1.0.12 has it.
- Round the maximum down to the entity's step (100 W), or keep the last one until it moved by more than a step; never above what the battery allows.
- The same for the discharge and the forced power, which share the code.
- A test: a voltage moving by tenths leaves the maximum as it is; a real drop of the current limit still lowers it at once.
<!-- SECTION:DESCRIPTION:END -->
