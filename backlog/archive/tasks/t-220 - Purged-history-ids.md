---
id: T-220
title: Purged history ids
status: Done
assignee:
  - '@t050-session'
created_date: '2026-12-20T14:30:22Z'
updated_date: '2026-12-20T15:06:44Z'
field_updated_at:
  status: '2026-12-20T15:06:44.631Z'
  assignee: '2026-12-20T14:42:46.206Z'
  content: '2026-12-20T15:06:44.632Z'
labels:
  - migration
  - agent
  - legacy-ids
milestone: m-0
dependencies: []
priority: high
ordinal: 90000
workflow_history:
  - at: '2026-12-20T14:30:23Z'
    status: Ready
  - at: '2026-12-20T14:42:46Z'
    from: Ready
    status: WIP
  - at: '2026-12-20T15:06:44Z'
    from: WIP
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Make the migration see an id whose states the recorder has purged but whose long-term statistics it still holds.

`_async_query_history` (`custom_components/sungrow_modbus/migration.py`) asks `states_meta` only. The recorder drops an id from there once its states are older than `purge_keep_days`, while `statistics_meta` keeps it for good. Found by T-050 (Migration at production scale), each case reproduced with synthetic statistics:

1. Setup after the package has been gone longer than the retention and its registry entries were deleted: the migration is not offered, and the statistics stay behind. The claim's own fallback asks the same question.
2. The switch to the YAML package's ids plans a rename instead of a join: the page says history and statistics move, the recorder refuses the statistics (`Cannot rename statistic_id`, one error per id). The old series continues under the YAML id, the newer one stays under the device-scoped id. Nothing is lost.
3. The switch to device-scoped ids does not archive the target: the statistics stay under the YAML id and the entity continues the older series at the target.

Also, smaller: the switch takes an id made from a name the integration has since changed (the power flow sensor, once 'code', now 'bitmask') for one the owner chose, and leaves it.

Done when the query also reads `statistics_meta`, `_async_numbered_slots_seen` and the archive id lookup still answer right with it, and the three cases are tests in `tests/test_entity_id_switch.py` and `tests/test_config_flow_migration.py`.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-20 15:47 CET: fixed: _async_query_history reads states_meta and statistics_meta; four tests, each failing on the old code; the wiki page follows. Running: make check, log /tmp/t050/gate.log. Uncommitted: custom_components/sungrow_modbus/migration.py, tests/test_entity_id_switch.py, tests/test_config_flow_migration.py, .wiki/wiki/concepts/legacy-id-adoption.md, .wiki/wiki/log.md, this task, backlog/SUMMARY.md. Next: commit once the gate is green (no push), then the switch on real data under T-050 (Migration at production scale). Left out: an id made from a name the integration has since changed still counts as the owner's.

2026-12-20 CET: make check: the code and its tests passed; the two failures were a word in a note of T-050 (fixed) and one in T-130 (Method and tool updates), not from here. On a copy of a production database the switch to device-scoped ids and back raised no refused rename, and every older row stayed as it was. Left as it is: an id made from a name the integration has since changed counts as the owner's and stays (one disabled sensor, preview entries only).

2026-12-20 CET: corrected: not one sensor but 17 of the simulated inverter's entities, for an entry made before 0.1.0a26; fixed in T-221 (Switch from every release).
<!-- SECTION:NOTES:END -->
