---
id: T-133
title: SG capability action
status: Decision
assignee: []
created_date: '2026-11-30T21:04:00Z'
labels:
  - integration
  - agent
milestone: m-1
dependencies: []
ordinal: 39000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide whether the run_capability_test action runs an SG string inverter's own capability test, as Diagnosis: start in an extended mode does, instead of refusing it (services._refuse_on_string_inverter).

Found in T-128 (Doc review round): on an SG entry the action raises not_on_string_inverter, while the button runs documented_capability_test. A script or automation can start the hybrid's test but not the SG's. Options: route the action to the SG's test under the same capability_test permission and testimony gate, or keep the refusal (its message now points at Diagnosis: start).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-10 10:47 CET: decided by the maintainer and built: run_capability_test runs an SG's own test under the same permission, testimony and cluster gates as Diagnosis: start; forced_startup, start_inverter and stop_inverter stay refused on an SG. tests/test_sg_capability_test.py starts the run through the action.
<!-- SECTION:NOTES:END -->
