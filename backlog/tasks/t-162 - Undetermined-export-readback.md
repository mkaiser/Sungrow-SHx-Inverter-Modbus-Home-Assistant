---
id: T-162
title: Undetermined export readback
status: Verify
assignee: []
created_date: '2026-12-08T12:54:44Z'
updated_date: '2026-12-18T22:17:01Z'
labels:
  - capability-test
  - agent
milestone: m-0
dependencies: []
priority: medium
ordinal: 47000
requires:
  - "event: a capability test at an inverter holding a 0 W export limit (BiergitKraft), ending in could-not-tell for 13074"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Stop leg B from reporting a decade error on 13074 when the export write scale was not determined: the run itself wrote the word divided by ten, so a readback compared against the specification's 1:1 says nothing about the device.

Evidence: BiergitKraft's SH10T on PEARL-H_B001.V001.P038, through a WiNet-S2 (.wiki/wiki/sources/sh10t-b001v001p038-3p-biergitkraft-anon-38431301666-battery-sbh100-winet-lan-2-summary.md). 13074 held 0 W, export_scale answered 'not determined', the run wrote word 90 for 900 W (src/sungrow_modbus/capability_test/base.py, the export branch of the write: no export_write_scale, so component.write with the map's scale), read 90 back, and readback.py judged 'two points, wrong slope', implicating the device. The document's outcome is 4 for that alone, and 'established' carries it to every later run, so a rerun never asks again. swo14's export check showed the same division (register-13074 page).

Plan: where export_write_scale is None, record the 13074 readback as not established (a verdict that names the undetermined scale) instead of comparing slopes, keep it out of outcome 4, and let a later run with a determined scale measure it; a test with a 0 W holding fixture.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 With an undetermined export scale, 13074's readback is not established and the outcome is not 4
- [ ] #2 A later run with the scale determined measures it
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-08: built. readback.py records a decade-off 13074 readback as INCONCLUSIVE (UNDETERMINED_SCALE) where export_write_scale is None; ledger.fold re-reads kept runs the same way (a schema-1 block, or conditions.export_write_scale without a factor) and lets a run's outcome 4 stand only while a current-revision finding does. Tests: tests/test_capability_test.py (both firmwares at 0 W), tests/test_capability_ledger.py (synthetic, and BiergitKraft's committed document folds 4 -> 3). Live verification: the next fold at that house after a release.

2026-12-08: released in 0.1.68. Next: a capability test run on 0.1.68 on an inverter holding 0 W export limit (BiergitKraft's SH10T is the known one) should show could-not-tell, not outcome 4, for 13074; then Done.
<!-- SECTION:NOTES:END -->
