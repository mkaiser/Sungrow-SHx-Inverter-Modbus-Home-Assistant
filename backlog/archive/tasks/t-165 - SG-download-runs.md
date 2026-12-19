---
id: T-165
title: SG download runs
status: Verify
assignee: []
created_date: '2026-12-10T07:51:25Z'
updated_date: '2026-12-10T08:34:08Z'
labels:
  - diagnosis
  - agent
milestone: m-0
dependencies: []
priority: medium
ordinal: 50000
requires:
  - "event: nicklas-la's first diagnostics download from the next release, with the kept runs in it"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Put an SG's kept capability test runs into its Download diagnostics, as Diagnosis: start's document already does.

Evidence: nicklas-la's SG15RT (#786). Five downloads, none with an sg_capability_test section, though the owner saw runs finish; .wiki/wiki/sources/nicklas-la-sg15rt-recording-2026-12-08-summary.md. The hybrid's download carries its runs (_carry_capability_test), the SG's does not.

Where: _async_string_inverter_diagnostics in custom_components/sungrow_modbus/diagnostics.py: after async_build, add documented_capability_test.async_section under DOCUMENT_KEY; its docstring says an SG has no capability test. Test: in tests/test_sg_capability_test.py, after a run the download carries the section, also after a reload (the runs come from the store). An iHomeManager's download hands on the last document held in memory, so a restart empties it: check the same there.

Unblocks: T-119 (SG capability test). The runs are kept 30 days, so the owner's earlier ones arrive with the first download after the release.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-10: built. diagnostics.py puts the kept runs into an SG's download from the store, also when the rest of the document failed to build; an iHomeManager's download carries them after a restart too. Tests: tests/test_sg_capability_test.py, tests/test_ihomemanager_capability_test.py, both across a reload. Live verification: nicklas-la's first download from the next release.
<!-- SECTION:NOTES:END -->
