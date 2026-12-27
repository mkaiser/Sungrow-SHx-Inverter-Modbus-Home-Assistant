---
id: T-297
title: Recorder silence at claim
status: Decision
assignee: []
created_date: '2026-12-27T12:56:27Z'
labels:
  - migration
  - agent
  - legacy-ids
milestone: m-1
dependencies: []
priority: high
ordinal: 153000
workflow_history:
  - at: '2026-12-27T12:56:28Z'
    status: Ready
parent_task_id: T-313
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide what setup and the id pages do when the recorder gives no answer about which legacy ids have history.

migration._async_query_history returns None for no answer, and three paths read that as 'no history' with 'or set()': flow_entity_ids.py (about lines 48-52: no id question is asked and ENTITY_IDS_NEW is stored), __init__.py's claim at setup (about 268-270: an entity is then created on a device-scoped id and never claimed later, because migration skips what is already registered), and migration.async_ids_with_history, used where a switch is planned (occupied targets planned as plain renames, which the recorder then refuses with a log line) and in _async_archive_id. _async_numbered_slots_seen in the same module handles None correctly. A recorder not yet answering at a first setup, or a failing query while the ids page is open, detaches an existing YAML user's history silently: against AGENTS.md's hard constraint on legacy ids. Tests cover a None answer only in tests/test_migration.py and tests/test_id_changes.py, none of these paths. Found in the code review of 2026-12-27, T-127 (Code review round), by reading; nothing was run unless said.

Options:
(a) Setup raises ConfigEntryNotReady while the recorder has not answered (only where the entry's style claims ids).
(b) Setup goes on without registering the entities that would claim, and retries the claim.
(c) Keep setup as is; only the flow shows the id question when the answer is unknown and refuses a switch planned without an answer.
The flow part of (c) is wanted in every case.
<!-- SECTION:DESCRIPTION:END -->
