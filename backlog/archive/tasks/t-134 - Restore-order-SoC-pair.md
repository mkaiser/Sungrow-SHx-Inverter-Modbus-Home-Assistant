---
id: T-134
title: 'Restore order: SoC pair'
status: Done
assignee: []
created_date: '2026-11-30T22:32:00Z'
updated_date: '2026-12-01T10:35:00Z'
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

2026-12-01: RESTORE_LAST replaced by RESTORE_AFTER_EXPORT_LIMIT in capability_test/procedure.py, whose comment says why: 13074 ignores writes on B001 while 13087 is off, so the limit goes back while the mode is still on. Restore order unchanged (RESTORE_FIRST, the rest, 13087, then the SoC pair). Test test_the_export_limit_goes_back_while_feed_in_limitation_is_still_on (tests/test_capability_test.py): a full async_restore after a run that lifted 13087 and moved 13074 and the SoC pair, on a unit whose 13074 drops writes while the mode is off, writes 13074 before 13087 and ends with every register on its original word; fails when 13087 is ordered before the rest. Rule added to the wiki page capability-test-restore. ruff, mypy, pytest (capability_test, _cli, _ha, _repairs, wiki: 1427 passed) green.
<!-- SECTION:NOTES:END -->
