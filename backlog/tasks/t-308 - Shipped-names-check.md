---
id: T-308
title: Shipped names check
status: Decision
assignee: []
created_date: '2026-12-27T12:58:32Z'
labels:
  - tooling
  - agent
milestone: m-1
dependencies: []
priority: low
ordinal: 164000
workflow_history:
  - at: '2026-12-27T12:58:33Z'
    status: Ready
parent_task_id: T-313
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide whether gen-check has to catch a hand edit of shipped_names.py.

scripts/generate/descriptions.py's 'shipped --check' re-renders from the file itself plus today's names, so deleting an earlier name from shipped_names.py passes, though AGENTS.md lists the file among those gen-check holds. Found in the code review of 2026-12-27, T-127 (Code review round), by reading; nothing was run unless said.

Options: (a) a test pinning the table against the recorded releases (the data of tests/test_entity_id_releases.py); (b) accept, and say so in AGENTS.md.
<!-- SECTION:DESCRIPTION:END -->
