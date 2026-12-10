---
id: T-165
title: SG download runs
status: Ready
assignee: []
created_date: '2026-12-10T07:51:25Z'
labels:
  - diagnosis
  - agent
milestone: m-0
dependencies: []
ordinal: 50000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Put an SG's kept capability test runs into its Download diagnostics, as Diagnosis: start's document already does.

Evidence: nicklas-la's SG15RT (#786). Five downloads, none with an sg_capability_test section, though the owner saw runs finish; .wiki/wiki/sources/nicklas-la-sg15rt-recording-2026-12-08-summary.md. The hybrid's download carries its runs (_carry_capability_test), the SG's does not.

Where: _async_string_inverter_diagnostics in custom_components/sungrow_modbus/diagnostics.py: after async_build, add documented_capability_test.async_section under DOCUMENT_KEY; its docstring says an SG has no capability test. Test: in tests/test_sg_capability_test.py, after a run the download carries the section, also after a reload (the runs come from the store). An iHomeManager's download hands on the last document held in memory, so a restart empties it: check the same there.

Unblocks: T-119 (SG capability test). The runs are kept 30 days, so the owner's earlier ones arrive with the first download after the release.
<!-- SECTION:DESCRIPTION:END -->
