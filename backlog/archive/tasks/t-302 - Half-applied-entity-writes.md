---
id: T-302
title: Half-applied entity writes
status: Done
assignee: []
created_date: '2026-12-27T12:57:37Z'
updated_date: '2026-12-28T02:32:07Z'
field_updated_at:
  content: '2026-12-28T02:32:07.470Z'
  status: '2026-12-28T02:32:07.470Z'
labels:
  - integration
  - agent
milestone: m-0
dependencies: []
parent_task_id: T-313
priority: medium
ordinal: 158000
workflow_history:
  - at: '2026-12-27T12:57:38Z'
    status: Ready
  - at: '2026-12-28T02:32:07Z'
    from: Ready
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide what an entity does when a write of several registers fails part way, and when another writer gets in between its check and its write.

Found in the code review of 2026-12-27, T-127 (Code review round), by reading; nothing was run unless said.
- entity._async_write raises on the first failed write without reading back and without undoing what went through. SgPowerLimitNumber switches 5007 on, then writes the setting: a lost second write leaves the SG limited at whatever the register held, and the interface shows the old state until a slow tier polls. EvChargerModeSelect writes the mode, then the charging word. time.py and switch.py write hour, then minute. Least: refresh after a failed write (a finally), so the half-applied state shows. Whether the SG number retries or reverts the switch is the maintainer's call.
- Check then act across an await: the export limit number (number.py) and the window time (time.py) check the test hold and the cluster hold once, then await Modbus round trips (the whole export_scale probe; a read before the write) and write without checking again. A run that takes the hold meanwhile gets an owner write inside its snapshot and restore bracket, which the restore undoes. Fix: repeat the refusals right before the write, or make the hold a lock both sides take.
- EvChargerModeSelect reads the charging word, checks held_off once, then writes mode and charging; PARALLEL_UPDATES serialises only within the select platform, so a switch.turn_off between the check and the second write is overwritten with on and the car restarts. Fix: check held_off again before the second write, or serialise the EV charger's writes per entry.
- number.py, when the write-scale probe reports left_changed (feed-in limitation lifted and not put back): only a log line and write_failed; no repair, no async_owner_wrote for the mode register, and the true path through the entity is untested. Options: a repair naming the register, or a retry of the restore at the next poll.
- The lost-answer handling ('a refusal has not landed, anything else may have', then async_owner_wrote) is written three times (entity.py, number.py, time.py); one helper on WritingEntity would hold all three and the second check.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Decided by the maintainer on 2026-12-27. 1. One helper on WritingEntity: the refusals (test hold, cluster hold) are repeated right before each write, the lost-answer handling ('a refusal has not landed, anything else may have', then async_owner_wrote) lives there once (entity.py, number.py, time.py use it), and a failed write of several registers ends in a refresh (finally), so a half-applied state shows.
2. EvChargerModeSelect checks held_off again before its second write.
3. number.py: when the write-scale probe reports left_changed, a repair naming the register, and async_owner_wrote for the mode register; a test through the entity.
4. SgPowerLimitNumber: no retry and no revert of the switch, only the refresh.
Tests: a lost second write per entity kind; a run taking the hold between check and write.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Done: gate exit 0, 15052 passed. The repair for a probe that left a register changed is not persistent and names both registers the probe can touch (13074, 13087): the probe's result does not say which.
<!-- SECTION:NOTES:END -->
