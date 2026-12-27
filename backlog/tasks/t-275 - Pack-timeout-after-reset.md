---
id: T-275
title: Pack timeout after reset
status: Ready
assignee: []
created_date: '2026-12-27T10:34:28Z'
updated_date: '2026-12-27T10:34:40Z'
field_updated_at:
  content: '2026-12-27T10:34:40.962Z'
labels:
  - battery
  - agent
milestone: m-0
dependencies: []
priority: medium
ordinal: 131000
workflow_history:
  - at: '2026-12-27T10:34:29Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Investigate and fix the battery pack's entities going unavailable on one timeout or lost connection at 10740 (#826, 1.0.9, about once a night at Korsberg's and polojoe's SH10RT-V112 over the LAN port).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
1. Read #826's two log lines (Korsberg 2026-12-26 20:35 'Connection lost before response', 2026-12-27 00:41 timeout; polojoe 2026-12-27 02:14 timeout), all read_input_registers(10740, 9) on unit 200.
2. Lead: T-265 (Ride out session resets) gave the inverter's coordinator RIDDEN_OUT (busy, failure, timeout, lost connection) and a same-poll retry after the link returns; SungrowBatteryCoordinator (custom_components/sungrow_modbus/coordinator.py) inherits TransitionLog.ridden_out = SETTLES_NOTHING (busy, failure only), so one inverter session reset during the pack's read takes its entities away at once and logs a warning.
3. Check whether the pack's read shares the inverter's connection and is retried once the link is back; extend RIDDEN_OUT (and the retry) to the pack, and likely the wallbox and EnergyBridge coordinators, with tests raising the real tmodbus exception types.
4. Draft the #826 reply (short) for the maintainer.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-27 11:40 CET: opened from #826 (Korsberg, polojoe on 1.0.9). Nothing changed yet.
<!-- SECTION:NOTES:END -->
