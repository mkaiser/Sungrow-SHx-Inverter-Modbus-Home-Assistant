---
id: T-280
title: Meter label on zero
status: Decision
assignee: []
created_date: '2026-12-27T11:52:37Z'
labels:
  - diagnosis
  - agent
milestone: m-1
dependencies: []
priority: low
ordinal: 136000
workflow_history:
  - at: '2026-12-27T11:52:38Z'
    status: Ready
parent_task_id: T-313
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide how document_label._has_meter stops calling a probe that answered 0 a meter, given that two committed documents are named by the wrong answer.

The probe path returns True on state 'present', and classify calls a word of 0 present; only the fallback checks > 0, though the docstring says a 0 is no meter (zero means absent). Two documents of code-imstillalive's installation (SH15T and SH25T on P067 behind a Logger, both named ...-battery-unknown-meter-logger.json) have probe 5741 present with values [0] and every meter reading 0; the wiki's installation page says the meter belongs to the Logger. tests/test_document_filenames.py holds the corpus to label_for. Found in the code review of 2026-12-27, T-127 (Code review round).

Options:
(a) Require a non-zero, non-sentinel word in the probe path and rename the two files (their wiki source pages and links with them).
(b) The same rule gated on the document schema, as was done at schema 30, so the two keep their names.
<!-- SECTION:DESCRIPTION:END -->
