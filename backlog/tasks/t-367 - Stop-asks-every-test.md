---
id: T-367
title: Stop asks every test
status: Verify
assignee:
  - '@build-t367'
created_date: '2027-01-01T01:40:30Z'
updated_date: '2027-01-01T10:17:31Z'
field_updated_at:
  status: '2027-01-01T09:40:19.007Z'
  assignee: '2027-01-01T09:40:19.007Z'
  content: '2027-01-01T10:17:31.815Z'
requires:
  - "event: a Home Assistant restart during an SG or wallbox capability test run, with its debug log: the run ends (SG at its next check, wallbox cancelled), the restore runs before core closes the link, no repair unless a charge watch outlasted 20 s"
labels:
  - capability-test
  - agent
milestone: m-0
dependencies: []
priority: medium
ordinal: 216000
workflow_history:
  - at: '2027-01-01T01:40:32Z'
    status: Ready
  - at: '2027-01-01T09:40:19Z'
    from: Ready
    status: WIP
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

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2027-01-01 09:41 CET: maintainer's decision: option 2. The documented engine (SG, iHomeManager) gets a request_stop of its own that ends the run at its next check, as the inverter's engine does, passed as stop= to write_owner.async_test_owns_writes; both wallbox runs pass stop= as a cancel of the run's own task, their shielded restore running first on the open link (the charge watch that does not fit in core's 20 s stays a repair). Record in doc/architecture.md and capability-test-restore.md when built; tests for a stop during a documented and a wallbox run.

2027-01-01 11:18 CET: built as decided (option 2). The documented engine (SG, iHomeManager) has request_stop: the check under way finishes and goes back, each later check is SKIPPED ('the run was asked to stop before this check', no try), conditions.stopped, the restore in full; documented_capability_test.async_run passes it as stop= to write_owner.async_test_owns_writes (kept if asked while a leftover goes back first). Both wallbox runs pass stop= as a cancel of their own task (_cancel_this_run), so the shielded restore runs on the open link; the unused no-op WallboxTestRunner.request_stop is gone. Tests: test_documented_capability_test.py (2), test_sg_capability_test.py, test_wallbox_capability_test_ha.py, test_wallbox_managed_ha.py (Home Assistant's shutdown jobs run as core's stage 1, tests/capability_test_helpers.async_run_shutdown_jobs); each fails with the change reverted. Recorded in doc/architecture.md and capability-test-restore.md. Gate: make check exit 2 only on ruff D401 in another builder's uncommitted tests/test_diagnosis_document_label.py; make test exit 0, 16598 passed, 1 skipped; mypy and ruff format clean. Verify: a Home Assistant restart during an SG or wallbox run, with its debug log.
<!-- SECTION:NOTES:END -->
