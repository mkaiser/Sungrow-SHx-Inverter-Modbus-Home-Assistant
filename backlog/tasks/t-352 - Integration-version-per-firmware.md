---
id: T-352
title: Integration version per firmware
status: Ready
assignee: []
created_date: '2026-12-30T20:59:25Z'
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
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
doc/firmware_support.md (scripts/generate/generate_firmware_support.py) should say which integration version each firmware column was tested with, so a reader can tell a finding on an old release from a current one (maintainer, 2026-12-30). Documents carry `library_version` from 1.1.0b1 (src/sungrow_modbus/diagnosis_document.py); none of the committed ones does yet. For older documents only `schema` narrows it: map each schema to the releases that wrote it (git tags against SCHEMA in diagnosis_document.py), shown as a range. Done when every column names the versions its diagnoses came from (the newest, or a range), generated, with gen-check and a test over the corpus.
<!-- SECTION:DESCRIPTION:END -->
