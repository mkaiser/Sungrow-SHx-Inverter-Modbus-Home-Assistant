# T115 - Restore safety: write back what fits in a shutdown (hard constraint)

Home Assistant cannot postpone a restart, and a run interrupted by one leaves every changed setting to the leftover
snapshot's repair; only a stopped inverter is started, by the 20 s shutdown job (`_arm_shutdown_guard`,
`capability_test.py`). Repairs already warns against a restart while a run holds the controls
(`write_owner.RESTART_NOTICE`).

Proposed: on `EVENT_HOMEASSISTANT_STOP` ask the run to restore within the 100 s stop stage, keep the snapshot until
each field is read back, and leave the rest to the repair as now. The maintainer's call, since it is a restore
under a deadline, beside T101.

## Status

- 2026-11-28: moved here from `Todo.md`'s entry; nothing started.
