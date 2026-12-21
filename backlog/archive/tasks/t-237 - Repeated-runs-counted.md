---
id: T-237
title: Repeated runs counted
status: Done
assignee:
  - '@claude'
created_date: '2026-12-21T14:31:53Z'
updated_date: '2026-12-21T16:18:35Z'
field_updated_at:
  status: '2026-12-21T16:18:35.504Z'
  assignee: '2026-12-21T16:14:49.874Z'
  content: '2026-12-21T16:18:08.552Z'
labels:
  - diagnosis
  - agent
milestone: m-0
dependencies: []
priority: low
ordinal: 100000
workflow_history:
  - at: '2026-12-21T14:31:53Z'
    status: Ready
  - at: '2026-12-21T16:14:49Z'
    from: Ready
    status: WIP
  - at: '2026-12-21T16:18:35Z'
    from: WIP
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Count each capability test run once in doc/firmware_support.md, also when several committed diagnoses of one inverter carry it.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-21 CET: a diagnosis carries its earlier kept runs, so a run is in every later file too: 20 of 224 runs are in two or more files, most of them peter-sm's. Ingesting peter-sm's twenty-fifth reading raised *forced charge*, *forced discharge* and *export power limit under a discharge* of P023 by one each, without a new check. Key a run by the inverter's stand-in serial and its `read_at` in scripts/generate/generate_firmware_support.py, and look at the other generators for the same.

2026-12-21 17:25 CET: done. `distinct_runs` in scripts/generate/firmware_measured.py unfolds every document and keys a run by stand-in serial and time: 299 stored runs, 260 distinct, no two copies differing. The page had also counted one row per document, the fold's strongest, which hid the other runs' results; every run counts now, as the page says. A lost answer is no readback. The other generators count devices or documents, not runs. Tests in tests/test_firmware_support.py.
<!-- SECTION:NOTES:END -->
