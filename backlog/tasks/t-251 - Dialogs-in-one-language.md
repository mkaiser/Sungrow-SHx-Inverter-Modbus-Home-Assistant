---
id: T-251
title: Dialogs in one language
status: Verify
assignee:
  - '@claude'
created_date: '2026-12-23T15:48:06Z'
updated_date: '2026-12-23T22:45:41Z'
field_updated_at:
  status: '2026-12-23T16:45:08.139Z'
  content: '2026-12-23T22:45:41.971Z'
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
  - at: '2026-12-23T16:45:08Z'
    from: WIP
    status: Verify
requires:
  - 'hands: the maintainer opens the converted dialogs on a Home Assistant whose system language is German and profile English'
  - "hands: a Home Assistant with system language de and profile language en opens a config flow and a repair"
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

2026-12-23 16:02 UTC: step 1 committed (not pushed), gate green. Next: step 2, the remaining texts() calls, starting at config_flow_search.py; resume: grep -n 'texts(' custom_components/sungrow_modbus/*.py. Uncommitted: none of this task's.

2026-12-23 16:20 UTC: decided by the maintainer: hybrid. Warnings -> translated errors; fixed one-of-a-few sentences -> step variants; device rows, progress lines, options-page state and repair lines stay code-built, with their dialog's description reduced so that block reads in the system language. Ruled out: ICU select/plural (hassfest parses placeholders with string.Formatter), the user's language (a flow context carries no user). Notifications stay as they are (code-built from end to end). Order: config_flow_entry, options_flow_ids, repairs/wallbox_manager, options_flow_page, search/pick.

2026-12-23 16:25 UTC: reconfigure/move, the last page's waiting line, the id switch page, repairs (restore aborts, all-back dash) and the wallbox manager (an issue per finding, options warning as an error) converted; gate green; committed. Next: options page sections (whole paragraph to flow_text, placeholders renamed to section names), then search/pick (step variants for search, progress actions per stage, nothing_found as a count, pick fully code-built). Seen, not fixed: capability_test_unfinished's confirm lists {registers} twice; not_restored's lines are English-only ('should be').

2026-12-23 16:47 UTC: all of steps 1-4 done; gate green (14092 passed). Options page: the four evidence sections are each one code-built paragraph (section_* in flow_text). Search: search/search_tried/search_not_detected steps, a progress action per stage, nothing_found by count, pick built whole. Guard: tests/test_flow_texts.py fails a texts-filled placeholder inside a larger translated text. Notifications, select rows, lists of settings stay code-built by decision. To verify by hand on a real Home Assistant with system language de and profile en: the YAML question (alert when the package runs), Change connection (move warnings), Search my network (progress lines change, pick page), a wallbox options page with a manager finding; each dialog in one language, alerts readable, no {placeholder} left on screen.

2026-12-23 22:35 UTC: shipped in 1.0.3. Still Verify: the hands check named in requires (system language de, profile en). Nothing uncommitted.
<!-- SECTION:NOTES:END -->
