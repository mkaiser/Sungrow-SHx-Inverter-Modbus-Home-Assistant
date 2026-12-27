---
id: T-307
title: InfluxDB helper recipes
status: Hands
assignee: []
created_date: '2026-12-27T12:58:29Z'
updated_date: '2026-12-28T02:56:35Z'
field_updated_at:
  content: '2026-12-28T02:56:35.311Z'
labels:
  - migration
  - agent
milestone: m-0
dependencies: []
parent_task_id: T-313
priority: medium
ordinal: 163000
workflow_history:
  - at: '2026-12-27T12:58:31Z'
    status: Ready
requires:
  - "hands: an InfluxDB 2.x server to run the recipes on"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide what scripts/helpers/influx_migration.py still prints, and whether influx_copy.py's 2.x path is offered before it ran on a 2.x server.

Found in the code review of 2026-12-27, T-127 (Code review round), by reading; nothing was run unless said.
- influx_migration.py step 3 prints 'influx -import -path=... -database=<db>_migrated' under 'Import into a NEW database, then compare'. The 1.x importer takes the database from the file's '# CONTEXT-DATABASE:' line, which influx_inspect export sets to the original (the reviewer read importer/v8/importer.go on the 1.8 branch). As printed, the rewritten export lands in the live database over the whole range and no _migrated copy exists.
- flux() prints range(start: 0) with no stop; run as printed it overwrites the new series' own points where old and new overlap; a comment asks for the stop by hand.
- --bucket and --database go unquoted into Flux strings and a shell line; pair.why from a --pairs download goes verbatim into comments. Both defaults are 'homeassistant'; Home Assistant's are 'home_assistant' (1.x) and 'Home Assistant' (2.x).
- influx_copy.py's V2.edge, V2.plan and V2.count_new call group() across an entity's float and string fields before first/count; Flux may refuse that as a schema collision (from the reviewer's memory, not verified). The class docstring says 2.x was never tried; the user skill offers it. The 2.x count is per field row.
- The mandatory dry run (V1.plan) asks every new series for its first point and counts every old series' whole history with no pause or heap guard, where the docstring promises pacing.

Options: (a) drop influx_migration.py's flux and import recipes in favour of influx_copy.py; (b) repair them (rewrite the CONTEXT-DATABASE line, a stop placeholder that fails if left in, quoting). For 2.x: (c) try it on a 2.x server before the skill offers it; (d) say untested in the skill.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Decided by the maintainer on 2026-12-27. (a) + (d). scripts/helpers/influx_migration.py loses its flux() and import recipes in favour of influx_copy.py (the printed import would land in the live database: the 1.x importer takes the database from the export's CONTEXT-DATABASE line); what remains gets quoted --bucket/--database and Home Assistant's defaults (home_assistant on 1.x, 'Home Assistant' on 2.x). The user skill and influx_copy.py's help say the 2.x path was never run on a 2.x server. The dry run's pacing (V1.plan) matches its docstring or the docstring is corrected. Unverified, kept in the task: group() across float and string fields on 2.x.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-27 14:54 CET: the doc round of T-128 (Doc review round) put a warning beside both pointers in doc/influx_migration_llm_guide.md (the missing stop; the CONTEXT-DATABASE line), so the guide no longer sends anybody into them unwarned; whether the recipes stay is still this task. Also for it: --pause, --since and --max-heap-mb reach only the 1.x copy and are silently ignored with --bucket; the skill's pacing advice does not say so (say 1.x only, or refuse them).

Implemented and committed; doc/development.md's script table line follows with the commit of T-305 (Dev tooling pins), which edits the same file. Stays open for the unverified part: group() across float and string fields on 2.x (V2.edge, V2.plan, V2.count_new), which needs a 2.x server.
<!-- SECTION:NOTES:END -->
