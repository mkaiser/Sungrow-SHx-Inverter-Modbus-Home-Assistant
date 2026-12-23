---
id: T-251
title: Dialogs in one language
status: WIP
assignee:
  - '@claude'
created_date: '2026-12-23T15:48:06Z'
updated_date: '2026-12-23T15:54:16Z'
field_updated_at:
  content: '2026-12-23T15:54:16.272Z'
labels:
  - integration
  - agent
milestone: m-0
dependencies: []
priority: medium
ordinal: 113000
workflow_history:
  - at: '2026-12-23T15:48:06Z'
    status: WIP
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Make every flow and repair dialog speak one language: no sentence chosen in code (texts.py, system language) inside a description the frontend translates (profile language).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
1. Entity-id question (config entity_ids, options promote): status sentences become translated errors (base legacy_package_still_loaded, field ids_whose); {status} placeholder gone. 2. Sweep the other ~135 texts() calls (22 modules): where a sentence lands inside a translated description, make it a step variant (a few fixed cases) or reduce the description to values so the dialog speaks one language. 3. A test that no translated description takes a texts() sentence as a placeholder. 4. Shrink texts.py's docstring to what remains.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-23 15:50 UTC: step 1 done (maintainer saw English dialog + German status, profile en / system de). flow_entity_ids.entity_ids_warnings; strings/german_texts edited, make gen; doc/architecture.md and doc/integration_migration.md updated. Gate green. Next, then step 2 starting from config_flow_search.py.
<!-- SECTION:NOTES:END -->
