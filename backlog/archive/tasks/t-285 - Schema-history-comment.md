---
id: T-285
title: Schema history comment
status: Done
assignee: []
created_date: '2026-12-27T11:52:40Z'
updated_date: '2026-12-28T02:15:27Z'
field_updated_at:
  content: '2026-12-28T02:15:27.110Z'
  status: '2026-12-28T02:15:27.110Z'
labels:
  - diagnosis
  - agent
milestone: m-0
dependencies: []
parent_task_id: T-313
priority: low
ordinal: 141000
workflow_history:
  - at: '2026-12-27T11:52:40Z'
    status: Ready
  - at: '2026-12-28T02:15:27Z'
    from: Ready
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide where the 140 lines of schema history in diagnosis_document.py live.

AGENTS.workflow.md asks for current state only, but the comment is the only full statement of what each schema number means for reading old documents; device-diagnosis/reference.md covers it in parts. Also open from the same review: recording.expand and recording.words are used only by tests (a reader API for a generator that does not exist), and device.refused_components likewise. Found in the code review of 2026-12-27, T-127 (Code review round).

Options:
(a) Move the history to device-diagnosis/reference.md and keep the last paragraph (what a bump costs).
(b) Name it in AGENTS.md as an allowed decision log and leave it.
For the test-only readers: delete them with their tests, or keep them and name the reader they wait for.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Decided by the maintainer on 2026-12-27. (a). The schema history comment in diagnosis_document.py moves to device-diagnosis/reference.md; the last paragraph (what a bump costs) stays in the code. recording.expand, recording.words and device.refused_components are deleted with their tests (readers for a generator that does not exist).
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Done: gate exit 0, 15041 passed.
<!-- SECTION:NOTES:END -->
