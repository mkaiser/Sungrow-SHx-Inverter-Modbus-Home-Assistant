---
id: T-294
title: Restore under closed link
status: Decision
assignee: []
created_date: '2026-12-27T12:46:08Z'
labels:
  - capability-test
  - agent
milestone: m-1
dependencies: []
priority: high
ordinal: 150000
workflow_history:
  - at: '2026-12-27T12:46:09Z'
    status: Ready
parent_task_id: T-313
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
