---
id: T-338
title: Version in diagnosis document
status: Ready
assignee: []
created_date: '2026-12-29T14:46:33Z'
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
