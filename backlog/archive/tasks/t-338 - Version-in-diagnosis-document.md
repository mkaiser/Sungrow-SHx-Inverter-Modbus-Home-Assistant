---
id: T-338
title: Version in diagnosis document
status: Done
assignee:
  - '@claude'
created_date: '2026-12-29T14:46:33Z'
updated_date: '2026-12-29T15:14:35Z'
field_updated_at:
  status: '2026-12-29T15:14:35.941Z'
  assignee: '2026-12-29T14:49:09.917Z'
  content: '2026-12-29T15:14:35.941Z'
labels:
  - diagnosis
  - agent
milestone: m-0
dependencies: []
priority: medium
ordinal: 189000
workflow_history:
  - at: '2026-12-29T14:46:33Z'
    status: Ready
  - at: '2026-12-29T14:49:09Z'
    from: Ready
    status: WIP
  - at: '2026-12-29T15:14:35Z'
    from: WIP
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Record which tool and version produced a diagnosis document (integration version from manifest.json and library version inside Home Assistant; the pinned wheel's version for the standalone script).

Today the document has only schema (34) and command_line ("home assistant diagnosis" / "home assistant diagnostics" from COLLECTED_BY_INTEGRATION, or the script's argv); no version anywhere, so a finding cannot be tied to the code that produced it.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
1. Library: a collected_by {tool, version, library_version} block in the document builder; schema bump (34 -> 35) with its changelog where schemas are documented (device-diagnosis/reference.md). 2. Integration (device_diagnosis.py, diagnosis_document.py): pass the manifest version. 3. Script: the wheel's version (importlib.metadata), within the PEP 723 pin. 4. Readers of results/ (generate_*.py, wiki lint, tests) tolerate old documents without the block. 5. Optionally show the version in the summary line and in the ingest skill's report.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-29 15:10 UTC: library_version (diagnosis_document.LIBRARY_VERSION, importlib.metadata of sungrow-modbus) second key of every document builder (assemble, wallbox, ihomemanager, logger, micro_inverter, string_inverter). No schema bump: SCHEMA's rule (absence says only 'older'; a bump costs every house its kept results). One value covers both producers: the integration pins the library to its own version, the script its wheel. reference.md (section order, meaning). Tests: test_diagnosis_api (every builder), test_gui_diagnosis_document (leading keys). make check running; then commit.

2026-12-29 15:20 UTC: make check green (15743 passed). Committed. Verified by tests on every builder; nothing live left.
<!-- SECTION:NOTES:END -->
