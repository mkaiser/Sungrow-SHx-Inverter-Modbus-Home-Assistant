---
id: T-181
title: SG auto repeat status
status: Done
assignee: []
created_date: '2026-12-12T22:24:23Z'
updated_date: '2026-12-13T07:48:45Z'
labels:
  - integration
  - agent
milestone: m-4
dependencies: []
ordinal: 63000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Show an SG's auto repeat on its device page.

Found in the code review of Integration: diagnosis and capability test. An SG's *Diagnosis: mode* offers auto repeat, and `continuous._documented_tick` runs its own test (`documented_capability_test.py`) on schedule, but `sensor.py` gives an SG none of *Diagnosis: next attempt*, *test runs*, the capability test summary or the bucket counters: they read the hybrid's ledger (`DiagnosisRunner.tests`), which an SG never fills. So an owner who switches auto repeat on sees *Diagnosis: current step* say `auto repeat: ...` and nothing about when the next run is or what has been established. An iHomeManager entry (`device_diagnosis.DeviceDiagnosisRunner`) has the same gap.

Done when an SG entry (and an iHomeManager's, if the same entities serve) has *Diagnosis: next attempt* from `continuous.next_start`, and a summary or counters read from `documented_runs` (`documented_ledger`), new entities named in `naming.OVERRIDES` and `GERMAN`, with a test that the entities exist on an SG and report its documented runs.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-13 CET: an SG's and an iHomeManager's device page now has Diagnosis: next attempt, test runs and test summary from its own documented ledger (sensor._add_documented_test, diagnosis_entities.DocumentedTestRunsSensor and DocumentedTestStatusSensor), the hybrid's names reused, so nothing new to translate. Found on the way: an SG entry never loaded its kept runs at setup, so auto repeat forgot what was established and its tries at every restart; DocumentedRuns.async_load_documented_runs now does, for an SG and an iHomeManager alike. tests/test_sg_capability_test.py.
<!-- SECTION:NOTES:END -->
