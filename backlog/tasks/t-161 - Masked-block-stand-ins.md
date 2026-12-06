---
id: T-161
title: Masked block stand-ins
status: Ready
assignee: []
created_date: '2026-12-06T01:46:20Z'
updated_date: '2026-12-06T01:54:12Z'
labels:
  - diagnosis
  - agent
  - privacy
milestone: m-4
dependencies: []
ordinal: 21900
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Publish a stand-in (a hash, as the serial's) for each wallbox block `WALLBOX_MASKED` blanks (`src/sungrow_modbus/dump.py`: input 21201-21206, input 21211-21214, holding 21250-21259), so two documents can tell whether a block differs between units without revealing it. Today both AC22E-01 documents carry these blocks as `null`. Both writers: `diagnosis_document.py` and `device-diagnosis/scripts/python/wallbox_direct.py` (which runs on the pinned wheel: `device-diagnosis/reference.md`); a schema bump. Unblocks T-040 (Wallbox unit identity); plan: `backlog/docs/doc-001 - Wallbox-plan.md`, section 6.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-06 02:58 CET: filed from T-040 (Wallbox unit identity) (42f5d68). Not started. Start at dump.WALLBOX_MASKED and the two writers named above; the stand-in should be the same hash the serial gets, so two documents compare.
<!-- SECTION:NOTES:END -->
