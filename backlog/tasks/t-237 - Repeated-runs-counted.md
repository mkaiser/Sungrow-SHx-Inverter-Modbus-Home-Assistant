---
id: T-237
title: Repeated runs counted
status: Ready
assignee: []
created_date: '2026-12-21T14:31:53Z'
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
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Count each capability test run once in doc/firmware_support.md, also when several committed diagnoses of one inverter carry it.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-21 CET: a diagnosis carries its earlier kept runs, so a run is in every later file too: 20 of 224 runs are in two or more files, most of them peter-sm's. Ingesting peter-sm's twenty-fifth reading raised *forced charge*, *forced discharge* and *export power limit under a discharge* of P023 by one each, without a new check. Key a run by the inverter's stand-in serial and its `read_at` in scripts/generate/generate_firmware_support.py, and look at the other generators for the same.
<!-- SECTION:NOTES:END -->
