---
id: T-134
title: 'Restore order: SoC pair'
status: Ready
assignee: []
created_date: '2026-11-30T22:32:00Z'
updated_date: '2026-12-01T09:20:00Z'
labels:
  - capability-test
  - agent
milestone: m-0
dependencies: []
ordinal: 40000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide whether the restore puts the state-of-charge pair before 13087 (export limit mode), which RESTORE_LAST names as last.

Found by T-127 (Code review round), unit Capability test: running it. `restore_order` (capability_test/procedure.py) puts RESTORE_FIRST first and RESTORE_LAST (export_power_limit_mode_raw) last, but `_async_restore` (capability_test/restore.py) then appends the pair in `soc_pair_order` after everything, so 13087 is not last whenever both SoC fields are snapshotted. Neither the code nor the wiki says why 13087 must be last; the restore order is the house's safety, so not changed without a decision.

Options:
1. Insert the pair before RESTORE_LAST: 13087 really last, as its name says. One test pinning the order.
2. Keep it as it is and say in RESTORE_LAST's comment that only the SoC pair follows it, and why that is safe.
3. Drop RESTORE_LAST if nothing needs 13087 last (needs the reason it was put there, from git log -S RESTORE_LAST).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-01: decided by the maintainer: state the rule, add the test; no change to any restore's order. Replace RESTORE_LAST with a named rule 'after the export limit (13074), which B001 ignores while 13087 is off' (wiki: register-13074), so the code says why rather than a position. Test: a full restore after a run that lifted 13087 and moved the SoC pair writes 13074 before 13087 and ends with every register back, read back.
<!-- SECTION:NOTES:END -->
