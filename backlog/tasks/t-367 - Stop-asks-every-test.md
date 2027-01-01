---
id: T-367
title: Stop asks every test
status: Decision
assignee: []
created_date: '2027-01-01T01:40:30Z'
labels:
  - capability-test
  - agent
milestone: m-1
dependencies: []
priority: medium
ordinal: 216000
workflow_history:
  - at: '2027-01-01T01:40:32Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide whether Home Assistant's stop asks the SG's, the iHomeManager's and both wallbox tests to end, as it asks the inverter's, so their shielded restore runs while the link is still up.

Found in the code review of the unit Integration: diagnosis and capability test. Only the inverter's run passes `stop=` to `write_owner.async_test_owns_writes` (`capability_test.py`, `request_stop`) and arms a shutdown job that starts a stopped inverter (`_arm_shutdown_guard`). `documented_capability_test.async_run` and both runs in `wallbox_capability_test.py` hold the controls without `stop`: at a stop the shutdown job waits on a run nobody asked to end, core's 20 s for shutdown jobs pass, core closes the connection, and the restore fails on a closed link. What was changed stays until the owner confirms the repair at the next start: an SG the start/stop check stopped (off by default), a car whose charge the wallbox test stopped, an iHomeManager's forced charge. Not seen on hardware; read from the code and from core's shutdown order (`.wiki/wiki/concepts/capability-test-restore.md`, *Home Assistant's stop is the limit*).

Options:
1. Pass `stop` as a cancel of the run's own task for those three drivers: the engines' restores are shielded (`src/sungrow_modbus/shield.py`), so a cancel at the shutdown job runs the restore first, on a link still open, within the 20 s where it fits. The wallbox's charge watch (up to minutes) will not fit and stays a repair. Tests: a stop during a documented run and a wallbox run puts back what fits (`tests/test_documented_capability_test.py`, `tests/test_wallbox_repairs.py`).
2. Give the documented engine a `request_stop` of its own (end at the next check, as the inverter's engine does), and use option 1 for the wallbox.
3. Leave it: a stop mid-run is rare, and the repair at the next start names what is left.

Recommendation: 1, a few lines per driver.
<!-- SECTION:DESCRIPTION:END -->
