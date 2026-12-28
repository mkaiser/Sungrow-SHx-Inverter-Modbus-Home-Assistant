---
id: T-329
title: Split YAML history
status: Ready
assignee: []
created_date: '2026-12-28T16:03:02Z'
labels:
  - migration
  - agent
  - legacy-ids
milestone: m-0
dependencies: []
priority: medium
ordinal: 184000
workflow_history:
  - at: '2026-12-28T16:03:02Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Tell the owner, on the move from the YAML package, about older history the package itself left behind at an earlier update, and offer to join it.

The package changed the unique id or platform of six entities in an update (daily and total consumed energy, the meter's active power and its three phases). An installation that took that update has two series for each: the plain id up to the update, and the id with _2 after it. The integration rightly takes over the living one (_2); the plain id's older years stay behind, with nothing said. Seen in the trial migration of T-084 (Clean migration at gerd).

To decide: only a line in doc/integration_migration.md and the migration skill, or a step that joins them (recorder/import_statistics up to the living series' first row, the old sums shifted by a constant; for the daily consumption rebuilt from its daily values, because the package's old sum was wrong there). Tests with synthetic values only.
<!-- SECTION:DESCRIPTION:END -->
