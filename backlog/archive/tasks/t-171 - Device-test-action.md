---
id: T-171
title: Device test action
status: Done
assignee:
  - '@claude'
created_date: '2026-12-10T10:06:36Z'
updated_date: '2026-12-13T14:15:18Z'
labels:
  - integration
  - person
milestone: m-0
dependencies: []
ordinal: 56000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide whether the run_capability_test action also runs the tests of wallbox, iHomeManager and Logger entries, which it refuses today in favour of their own buttons.

The maintainer asked to be reminded (2026-12-10); left over from T-133 (SG capability action). Proposed: wait until somebody asks for it, or until the iHomeManager's and the Logger's tests have run on hardware (T-120 (iHomeManager capability test), T-121 (Logger capability test)).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-13 15:03 CET: the maintainer chose option 2, every device now. Every device already has its own start button (inverter, SG, wallbox entry, iHomeManager and Logger entries, the Site's Start all); the actions now take them all: run_capability_test runs a wallbox's and an iHomeManager's own test, and on a Site every inverter's one after another (SiteDiagnosis.async_start takes the action's mode); run_diagnosis reads any device, a Site's inverters at once. Refused: a Logger's test (no_capability_test, it has none), forced startup anywhere but a hybrid (forced_startup_hybrid_only), start and stop on anything but an inverter (not_on_wallbox, reworded). Tests: tests/test_device_actions.py (8), two in test_site.py, one in test_site_diagnosis.py; doc/integration_help.md, doc/architecture.md. Gate-16 green (11853 passed).
<!-- SECTION:NOTES:END -->
