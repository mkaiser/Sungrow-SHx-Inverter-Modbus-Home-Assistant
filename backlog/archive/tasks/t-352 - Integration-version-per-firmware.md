---
id: T-352
title: Integration version per firmware
status: Done
assignee: []
created_date: '2026-12-30T20:59:25Z'
updated_date: '2026-12-31T07:15:25Z'
field_updated_at:
  status: '2026-12-31T07:15:25.023Z'
  content: '2026-12-31T07:15:25.023Z'
labels:
  - docs
  - agent
milestone: m-0
dependencies: []
priority: low
ordinal: 203000
workflow_history:
  - at: '2026-12-30T20:59:26Z'
    status: Ready
  - at: '2026-12-31T07:06:02Z'
    from: Ready
    status: WIP
  - at: '2026-12-31T07:15:25Z'
    from: WIP
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
doc/firmware_support.md (scripts/generate/generate_firmware_support.py) should say which integration version each firmware column was tested with, so a reader can tell a finding on an old release from a current one (maintainer, 2026-12-30). Documents carry `library_version` from 1.1.0b1 (src/sungrow_modbus/diagnosis_document.py); none of the committed ones does yet. For older documents only `schema` narrows it: map each schema to the releases that wrote it (git tags against SCHEMA in diagnosis_document.py), shown as a range. Done when every column names the versions its diagnoses came from (the newest, or a range), generated, with gen-check and a test over the corpus.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-31 08:15 CET: done. doc/firmware_support.md's column keys have an Integration column: the oldest to newest release a column's diagnoses came from, by library_version (from 1.1.0b1) or else the releases that wrote the schema (scripts/generate/tables/schema_releases.py, held to the v* tags by tests/test_firmware_support_versions.py wherever tags are present, so the release run catches a SCHEMA bump not entered). Gate green.
<!-- SECTION:NOTES:END -->
