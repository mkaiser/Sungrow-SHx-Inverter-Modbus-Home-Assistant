---
id: T-074
title: Energy sums after gap
status: Done
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-01T11:17:00Z'
labels:
  - migration
  - agent
  - legacy-ids
milestone: m-0
dependencies: []
ordinal: 5000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Should the integration repair the Energy dashboard's sums after a long gap itself?
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
**Should the integration repair the Energy dashboard's sums after a long gap itself?**

After more than ten days between the YAML package's last statistics and the first start, each lifetime counter's
sum restarts at 0 and the dashboard shows one hugely negative hour
(`.wiki/wiki/sources/gerd-ha-migration-2026-11-21-summary.md`). The migration guide gives the manual repair
(`recorder/adjust_sum_statistics`, `doc/integration_migration.md`); a Repairs issue with a fix could do it in one
click, at the price of writing to the user's statistics. The maintainer's call.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
- 2026-11-28: moved here from `Todo.md`'s entry; nothing started.

2026-12-01: decided by the maintainer: a Repairs issue with a one-click fix. On first start after a migration, detect the gap per lifetime counter; raise a Repairs issue naming the affected sensors and the size of the jump; its confirm calls recorder.adjust_sum_statistics. Writes to the owner's statistics only on that confirm. Never from production data in tests: synthetic values (AGENTS.md).

Done: custom_components/sungrow_modbus/energy_sums.py. Each adopted sum-keeping counter (total and total_increasing, legacy ids only) is checked from its registry entry's creation hour: the first compiled hour whose sum fell by more than it holds is a restart. A Repairs issue (energy_sum_restart) lists each sensor, jump and hour; its confirm re-reads and calls the recorder's async_adjust_statistics, the guide's repair. Looks at setup and past each hour until the first hour is compiled; nothing written before confirm. Tests: tests/test_energy_sums.py, synthetic statistics. Guide and wiki updated.
<!-- SECTION:NOTES:END -->
