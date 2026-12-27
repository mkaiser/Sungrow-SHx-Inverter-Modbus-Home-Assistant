---
id: T-297
title: Recorder silence at claim
status: WIP
assignee:
  - '@fable-313'
created_date: '2026-12-27T12:56:27Z'
updated_date: '2026-12-27T23:20:18Z'
field_updated_at:
  status: '2026-12-27T23:07:14.270Z'
  assignee: '2026-12-27T23:07:14.270Z'
  content: '2026-12-27T23:20:18.766Z'
labels:
  - migration
  - agent
  - legacy-ids
milestone: m-0
dependencies: []
parent_task_id: T-313
priority: high
ordinal: 153000
workflow_history:
  - at: '2026-12-27T12:56:28Z'
    status: Ready
  - at: '2026-12-27T23:07:14Z'
    from: Ready
    status: WIP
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

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Decided by the maintainer on 2026-12-27: (a) narrowed, plus the flow part of (c).
Narrow by construction: recorder is in manifest.json's after_dependencies, so a configured recorder is loaded at our setup and 'not loaded' rightly reads as no history (set()); None comes only from SQLAlchemyError or RuntimeError in migration._async_query_history.
1. Setup (__init__.py's claim): raise ConfigEntryNotReady only when the style claims ids, the slot is determined, the recorder answered None and at least one entity would still be claimed (not in the registry yet). An established installation is never held back by a database hiccup. The log line names the recorder.
2. Switch planning: migration.async_ids_with_history passes None on (no 'or set()'); the switch plan and _async_archive_id refuse with an error the options flow shows (the recorder did not answer, try again).
3. Flow (flow_entity_ids.async_legacy_ids): registry knows no legacy id and the recorder said None -> show the id question with a text of its own (could not check for YAML package history; if you ran the package, keep its ids); example from legacy_entity_ids(slot), not min(known). New translation key through scripts/generate/tables/ (en, de), make gen.
4. Tests: a None answer on each path (flow, claim at setup, switch plan), the not-ready case, and 'already registered, no retry'.
_async_numbered_slots_seen handles None already and stays.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-28 00:2x CET: done, make check green (14904 passed). migration: _async_query_history's None is passed on (async_ids_with_history, its duplicate, is gone), RecorderSilentError from the switch plan and the archive id, async_claim_needs_history; __init__: ConfigEntryNotReady (exceptions.recorder_silent_at_claim) only while a claim depends on the answer; flow_entity_ids: the question is asked with base error ids_history_unknown and count '?'; options_flow_ids: abort recorder_silent; id_changes.async_finish_move keeps the move for the next setup. With the recorder silent from the start the options page already refused with legacy_slot_unknown (the slot cannot be told either). Tests: tests/test_recorder_silence.py. Wiki: legacy-id-adoption.
<!-- SECTION:NOTES:END -->
