---
id: T-280
title: Meter label on zero
status: Done
assignee: []
created_date: '2026-12-27T11:52:37Z'
updated_date: '2026-12-28T02:15:26Z'
field_updated_at:
  content: '2026-12-28T02:15:26.214Z'
  status: '2026-12-28T02:15:26.214Z'
labels:
  - diagnosis
  - agent
milestone: m-0
dependencies: []
parent_task_id: T-313
priority: low
ordinal: 136000
workflow_history:
  - at: '2026-12-27T11:52:38Z'
    status: Ready
  - at: '2026-12-28T02:15:26Z'
    from: Ready
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide how document_label._has_meter stops calling a probe that answered 0 a meter, given that two committed documents are named by the wrong answer.

The probe path returns True on state 'present', and classify calls a word of 0 present; only the fallback checks > 0, though the docstring says a 0 is no meter (zero means absent). Two documents of code-imstillalive's installation (SH15T and SH25T on P067 behind a Logger, both named ...-battery-unknown-meter-logger.json) have probe 5741 present with values [0] and every meter reading 0; the wiki's installation page says the meter belongs to the Logger. tests/test_document_filenames.py holds the corpus to label_for. Found in the code review of 2026-12-27, T-127 (Code review round).

Options:
(a) Require a non-zero, non-sentinel word in the probe path and rename the two files (their wiki source pages and links with them).
(b) The same rule gated on the document schema, as was done at schema 30, so the two keep their names.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Decided by the maintainer on 2026-12-27. (b). document_label._has_meter's probe path requires a non-zero, non-sentinel word (zero means absent), gated on the document schema as was done at schema 30, so the two committed documents of code-imstillalive's installation keep their names. A test for a probe answering 0 on the new schema.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Done: gate exit 0, 15041 passed.
<!-- SECTION:NOTES:END -->
