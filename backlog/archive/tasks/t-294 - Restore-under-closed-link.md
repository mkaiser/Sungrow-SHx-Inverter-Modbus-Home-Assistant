---
id: T-294
title: Restore under closed link
status: WIP
assignee:
  - '@fable-313'
created_date: '2026-12-27T12:46:08Z'
updated_date: '2026-12-27T23:06:12Z'
field_updated_at:
  status: '2026-12-27T22:31:35.575Z'
  assignee: '2026-12-27T22:31:35.575Z'
  content: '2026-12-27T23:06:12.994Z'
labels:
  - capability-test
  - agent
milestone: m-0
dependencies: []
parent_task_id: T-313
priority: high
ordinal: 150000
workflow_history:
  - at: '2026-12-27T12:46:09Z'
    status: Ready
  - at: '2026-12-27T22:31:35Z'
    from: Ready
    status: WIP
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide how a capability test's restore keeps its connection when the entry unloads, reloads or Home Assistant stops while part B has written.

The restore is shielded, but the connection it needs is closed under it. Unload, reload and an options change that reloads: core's modbus connection registers entry.async_on_unload(release); ConfigEntry runs the on_unload callbacks first, then cancels background tasks and waits 10 s; release() closes the shared connection when the last holder leaves, and modbus_connection makes a close permanent (later requests raise ClientClosedError). Home Assistant stop: core closes every shared connection on EVENT_HOMEASSISTANT_STOP, right after the background tasks got cancel(). So every restore read and write raises, nothing is put back, the snapshot stays and the repair appears at the next setup; the house carries the test's values meanwhile, and on a reload the old task's failing restore runs beside the new setup. A managed wallbox run is hit when the inverter entry reloads. The comment in capability_test.py ('Home Assistant waits up to 100 s for it when it stops') and the capability-test-restore wiki page promise otherwise; _arm_shutdown_guard's docstring already admits a cancelled task's finally cannot rely on the connection. No test sees a closed connection: they patch entry_setup.async_get_unit with a mock, and none reloads during part B. The reviewer read Home Assistant's installed source; nothing was run. Minor, related: after a reload mid-run whose restore did succeed, the cancel path never calls async_clear, so the repair raised at setup stays up. Found in the code review of 2026-12-27, T-127 (Code review round).

Options:
(a) async_unload_entry asks the run to stop and awaits the runner to its end before unloading, with no deadline.
(b) The run takes its own hold on the connection (a second async_get_unit holder, released in the run's finally), so the entry's release is not the last one.
(c) For Home Assistant's stop, a shutdown job for every writing run (stage 1 has 20 s), and the wiki page and the comment say what is really waited for.
(a) or (b) is needed for unload and reload; (c) for the stop. First step either way: a test that closes the connection under a restore.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Decided by the maintainer on 2026-12-27: (b) + (c), test first.
1. Test first, failing today: through core's real homeassistant/components/modbus/connection.py (not the async_get_unit mock), reload the entry while part B has written; assert the restore's writes land.
2. (b): CapabilityTestRunner.async_run holds an async_get_temporary_unit (a hold not tied to the entry) for the whole run, released after the restore and the leftover bookkeeping. Not a second async_get_unit: core counts holds per entry id and unit id, so it adds nothing, and its release is on the entry's unload. Same hold for the wallbox runners and the repair flow's async_restore.
3. Reload: the new setup raises ConfigEntryNotReady while the old run of the same entry is still restoring (registry in hass.data by entry id). write_owners lives on runtime_data, so otherwise the new entities could write during the old restore, and the setup would raise a repair for a restore in progress.
4. (c) Home Assistant stop: a shutdown job for every run that has written, not only a stopped inverter: request_stop, then await the run's end. Core gives stage 1 20 s (STOPPING_STAGE_SHUTDOWN_TIMEOUT), then cancels background tasks and EVENT_HOMEASSISTANT_STOP closes every connection whatever holds it; beyond 20 s the snapshot and the repair at the next start cover it. The comment in capability_test.py and the wiki page capability-test-restore say exactly that: no deadline of ours, core's stop is the limit.
5. The cancel path calls async_clear when the restore completed.
Read from core's installed source (connection.py _async_acquire/release, config_entries._async_process_on_unload: on_unload callbacks first, then cancel and 10 s wait; core.async_stop), nothing run.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-27 21:37 CET: decided and planned (see plan), not started. Owed at implementation: wiki capability-test-restore with core's stop limit (20 s stage 1, connections closed at EVENT_HOMEASSISTANT_STOP) and the hold keying. Uncommitted: this file.

2026-12-27 23:5x CET: implemented, make check running (/tmp/check-294.log), uncommitted. The hold moved into write_owner.async_test_owns_writes, the one place every writing run and repair passes: it takes a temporary hold on the link per entry (async_get_temporary_unit), counts runs per entry in hass.data (run_holds; __init__.async_setup_entry raises ConfigEntryNotReady while one holds), keeps the runtime by reference (an unloaded entry has no runtime_data: the old release raised AttributeError there, found by the test) and registers a shutdown job that asks the run to end (stop=, the inverter runner's request_stop) and waits for the hold. capability_test.py clears the repair after a completed restore on the cancel path. Test: tests/test_capability_test_closed_link.py, through core's real connection sharing with a mock whose close is final; fails on the old code with one word left changed (33046), passes now. The reload is triggered at the tenth write: the mock never suspends, so the first writes run inside the task's eager start, before the entry knows a task to cancel. Wiki: capability-test-restore rewritten for it. Files: custom_components/sungrow_modbus/{write_owner,capability_test,__init__}.py, tests/test_capability_test_closed_link.py, tests/test_capability_test_ha.py (two shutdown jobs now), .wiki/wiki/concepts/capability-test-restore.md. Not watched on hardware: a stop of Home Assistant during a run.

2026-12-28 00:06 CET: make check green (14888 passed, exit 0) after the setup exception got its translation (exceptions.restore_in_progress, en and de; tests/test_quality_scale.py asked for it). Done; the unwatched stop on hardware is T-316 (Stop during a run).
<!-- SECTION:NOTES:END -->
