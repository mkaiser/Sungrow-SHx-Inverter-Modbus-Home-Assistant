---
id: T-223
title: Move with history
status: Done
assignee:
  - '@t050-session'
created_date: '2026-12-20T16:54:05Z'
updated_date: '2026-12-20T17:47:31Z'
field_updated_at:
  status: '2026-12-20T17:47:31.616Z'
  content: '2026-12-20T17:47:31.616Z'
labels:
  - migration
  - agent
  - legacy-ids
milestone: m-3
dependencies: []
priority: high
ordinal: 91000
workflow_history:
  - at: '2026-12-20T16:54:05Z'
    status: Ready
  - at: '2026-12-20T17:00:28Z'
    from: Ready
    status: WIP
  - at: '2026-12-20T17:47:31Z'
    from: WIP
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Offer the standard migration path as one choice in setup: the YAML package's sensors move to device-scoped ids and their history and statistics move with them.

Today it takes two visits: setup with 'Migrate my existing entities', then Configure > Entity IDs. Setup has 'Start fresh' filled in, which leaves the old history behind.

Done when:
1. the setup question has three answers where a YAML package was here: move to device-scoped ids with history (filled in), keep the YAML package's ids, start fresh; the promotion of a diagnostics entry asks the same;
2. the first answer claims the old ids and then moves them, in one setup, by the two steps that exist (async_claim_legacy_ids, async_switch_entity_ids), and an interrupted setup resumes or leaves the entry on the old ids, never in between;
3. the ids_changed repair and the diagnostics download list each move, as the options switch does;
4. tests against a real recorder cover the current and the 2025 file, two inverters, and an entry deleted and added again;
5. doc/migration.md, its diagram, doc/integration_migration.md, the help texts (English and German) and the wiki say so.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-20 18:20 CET: code, texts, docs, diagram and wiki written, uncommitted. Setup offers move (filled in) / keep / start fresh; id_changes.async_note_moving stores the claimed ids before the platforms, async_finish_move renames them after. tests/test_move_with_history.py (14, real recorder) passes: current and 2025 file, orphans and deleted entries, second inverter, interrupted setup, late entity, delete and re-add, package put back later. Full gate running (/tmp/t223/gate.log). Left: gate green, commit, archive; no push.

2026-12-20 18:46 CET: the first full gate failed 4 of 13,164, all in tests/test_entity_id_releases.py (v0.1.0a1, v0.1.0a2): the skip of entities without object_id_base also hit the options switch. Now only for the move in setup (migration.py, async_plan_id_switch, only=); 124 affected tests pass. Second full gate running since 18:30: /tmp/t223/gate.log, last line 'gate exit N'. Next: if 0, commit with commit.py -F /tmp/t223/msg and the files of this task (all uncommitted, not t-219), archive; no push.

2026-12-20 18:47 CET: done. make check: exit 0, 13164 passed, 1 skipped. Tested with the simulated inverter and a real recorder, not at a real house.
<!-- SECTION:NOTES:END -->
