---
id: T-308
title: Shipped names check
status: Done
assignee: []
created_date: '2026-12-27T12:58:32Z'
updated_date: '2026-12-28T02:56:34Z'
field_updated_at:
  content: '2026-12-28T02:56:34.026Z'
  status: '2026-12-28T02:56:34.026Z'
labels:
  - tooling
  - agent
milestone: m-0
dependencies: []
parent_task_id: T-313
priority: low
ordinal: 164000
workflow_history:
  - at: '2026-12-27T12:58:33Z'
    status: Ready
  - at: '2026-12-28T02:56:34Z'
    from: Ready
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide whether gen-check has to catch a hand edit of shipped_names.py.

scripts/generate/descriptions.py's 'shipped --check' re-renders from the file itself plus today's names, so deleting an earlier name from shipped_names.py passes, though AGENTS.md lists the file among those gen-check holds. Found in the code review of 2026-12-27, T-127 (Code review round), by reading; nothing was run unless said.

Options: (a) a test pinning the table against the recorded releases (the data of tests/test_entity_id_releases.py); (b) accept, and say so in AGENTS.md.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Decided by the maintainer on 2026-12-27. (a). A test pins shipped_names.py against the recorded releases (the data of tests/test_entity_id_releases.py), so deleting an earlier name fails; AGENTS.md's list of generated files stays true.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Done: gate 15052 passed (its one failure was another task's file mode, fixed). 14 earlier names are not held: entities the recorded releases (tests/data/released_entity_ids.json, up to v0.1.80) never created. The data ends at v0.1.80; extending it to the 1.0.x releases is not part of this task.
<!-- SECTION:NOTES:END -->
