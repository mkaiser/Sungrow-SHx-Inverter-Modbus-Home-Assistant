---
id: T-223
title: Move with history
status: Ready
assignee:
  - '@t050-session'
created_date: '2026-12-20T16:54:05Z'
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
