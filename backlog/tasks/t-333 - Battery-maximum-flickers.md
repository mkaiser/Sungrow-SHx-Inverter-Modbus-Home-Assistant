---
id: T-333
title: Battery maximum flickers
status: Verify
assignee: []
created_date: '2026-12-29T13:05:15Z'
updated_date: '2026-12-30T17:24:03Z'
field_updated_at:
  status: '2026-12-30T16:57:42.137Z'
  content: '2026-12-30T17:24:03.993Z'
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
  - at: '2026-12-30T16:43:43Z'
    from: Ready
    status: WIP
  - at: '2026-12-30T16:57:42Z'
    from: WIP
    status: Verify
requires:
  - "event: a release carrying it, and an owner whose battery limit comes from its BMS sees no capabilities-too-often warning in a day"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Keep the maximum of the battery power settings still while the battery's voltage wobbles.

Battery max. charging power (number.py, SungrowNumber.native_max_value -> _battery_maximum) takes its maximum from the battery's live current limit and voltage (sungrow_modbus.battery.ceiling), so it moves by a few watts with most readings. Home Assistant counts each move as a change of the entity's capabilities, and after 100 in an hour logs once that the entity 'is updating its capabilities too often, please create a bug report' (helpers/entity.py, CAPABILITIES_UPDATE_LIMIT). Harmless, but it asks owners to report a bug. 1.0.12 has it.
- Round the maximum down to the entity's step (100 W), or keep the last one until it moved by more than a step; never above what the battery allows.
- The same for the discharge and the forced power, which share the code.
- A test: a voltage moving by tenths leaves the maximum as it is; a real drop of the current limit still lowers it at once.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-30 17:54 CET: power_from_bms floors to BMS_STEP_W (100 W), a figure under one step stays exact; tests updated to the floored 2000/11200 W. Gate re-running; uncommitted: battery/power.py, tests/test_battery_power.py, test_number.py, test_capability_test_run.py.

2026-12-30 18:24 CET: committed 539bf36 after a green gate (15992 passed); in Verify until a release reaches a BMS-limited owner.
<!-- SECTION:NOTES:END -->
