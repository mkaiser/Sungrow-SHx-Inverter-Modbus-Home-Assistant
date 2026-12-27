---
id: T-275
title: Pack timeout after reset
status: Done
assignee: []
created_date: '2026-12-27T10:34:28Z'
updated_date: '2026-12-28T03:06:15Z'
field_updated_at:
  content: '2026-12-28T03:06:15.172Z'
  status: '2026-12-28T03:06:15.172Z'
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
  - at: '2026-12-28T03:06:15Z'
    from: Ready
    status: Done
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

2026-12-27 23:15 CET (T-061 (Ingest new diagnoses) run): traced, nothing changed. The line is `TransitionLog._log_transitions` (`custom_components/sungrow_modbus/coordinator.py:236` in 1.0.8 and 1.0.9, the warning at 236-241 on main), reached because `SungrowBatteryCoordinator` (coordinator.py:669) inherits `ridden_out = SETTLES_NOTHING` (coordinator.py:172) while only `SungrowDataUpdateCoordinator` sets `RIDDEN_OUT` (coordinator.py:367, timeout and lost connection added by T-265 (Ride out session resets)). So a pack that answered before loses its entities on the first `ModbusTimeoutError` or `ModbusConnectionError` at its summary read (protocol 10740, 9 registers), with no count to `UNSETTLED_POLLS` and no same-poll retry; `_reading()` (coordinator.py:646) is not involved, the failure arrives inside the report. New against the plan: Korsberg's first line (2026-12-26 20:35, *Connection lost before response was received*) is on 1.0.8, so the gap is as old as the fix of T-265 (Ride out session resets), not a 1.0.9 change; all three lines are *1 occurrence*, one per night per house, and none says the entities stayed away (the next medium poll logs *answering again* at info). No diagnosis came with the three comments. A fourth SH10RT-V112 behind a proxy (JP, 51.04, ingested today) shows the same shape from the other side: blocks that time out at 10 s. Uncommitted: this note.

Done: gate exit 0, 15056 passed. The pack only: a wallbox entry of its own and an EnergyBridge (dead while the house islands) have nobody to vouch for the link, so they keep going unavailable at once. The reply draft for #826 is in tmp/replies.md, for the maintainer to post. Not proven on hardware: the three log lines are all there is.
<!-- SECTION:NOTES:END -->
