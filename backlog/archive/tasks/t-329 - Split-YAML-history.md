---
id: T-329
title: Split YAML history
status: Done
assignee: []
created_date: '2026-12-28T16:03:02Z'
updated_date: '2026-12-28T21:39:31Z'
field_updated_at:
  content: '2026-12-28T21:39:31.925Z'
  status: '2026-12-28T21:39:31.925Z'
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
  - at: '2026-12-28T21:39:31Z'
    from: Ready
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Tell the owner, on the move from the YAML package, about older history the package itself left behind at an earlier update, and offer to join it.

The package changed the unique id or platform of six entities in an update (daily and total consumed energy, the meter's active power and its three phases). An installation that took that update has two series for each: the plain id up to the update, and the id with _2 after it. The integration rightly takes over the living one (_2); the plain id's older years stay behind, with nothing said. Seen in the trial migration of T-084 (Clean migration at gerd).

To decide: only a line in doc/integration_migration.md and the migration skill, or a step that joins them (recorder/import_statistics up to the living series' first row, the old sums shifted by a constant; for the daily consumption rebuilt from its daily values, because the package's old sum was wrong there). Tests with synthetic values only.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-28 17:54 CET: read from the package's git history: more than six. Same name and platform domain, new unique id or platform: daily and total consumed energy and the filtered one (2024-11-01), MPPT3 voltage and current and the meter's active power with its three phases (2025-11-14), export power limit mode (2024-09-30), the meter power once before (2023-02-06). So it is found by data, never by a list: an adopted id ending in a number (migration._numbered) whose plain id has statistics. A cheap middle way: add the pair plain id -> new id to id_changes with a why of its own. The repair then names it, and the InfluxDB copy, which reads that list, joins the older series there by itself. Joining in Home Assistant's own statistics writes to them; done once by hand, additive, only hours before the living series' first row. Decisions asked.

2026-12-28 21:44 CET: decided by the maintainer: B, the notice and the join in Home Assistant's statistics.

2026-12-28 22:07 CET: built as custom_components/sungrow_modbus/split_history.py: a repair names each pair and joins on confirmation; the pair goes into id_changes (why split_by_yaml) without raising the ids repair again. Differs from the join done by hand: the older sums start at 0 and the living sums move by one constant, because Home Assistant shows a series' first hour as its whole sum. Tested against a real recorder with synthetic values; not tried on a real installation's database.

2026-12-28 22:45 CET: built in c8b124d, full gate green. Not tried on a real installation's database.

2026-12-29 15:27 CET (save): #836 (Dunker88): where the old and the new id took turns, the join takes only the hours before the living series begins; the old id's hours in a later gap stay out, and after the join they are never offered again (async_find reads the old series only up to `begins`). Nothing is deleted. Goes on in T-334 (Split history gaps).
<!-- SECTION:NOTES:END -->
