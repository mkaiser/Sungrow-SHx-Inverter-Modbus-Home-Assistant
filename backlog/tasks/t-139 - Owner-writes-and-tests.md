---
id: T-139
title: Owner writes and tests
status: Ready
assignee: []
created_date: '2026-12-01T06:24:00Z'
updated_date: '2026-12-01T09:33:00Z'
labels:
  - integration
  - agent
milestone: m-0
dependencies: []
ordinal: 45000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide two edges of the owner's controls against the capability test's interlock.

Found by T-127 (Code review round), unit Integration: entities.
1. entity.py:396-410 and number.py:218-219: only a write that was answered reaches async_owner_wrote. A write whose answer was lost (timeout, lost connection) may have landed; then a leftover snapshot's repair can write the old value back over the owner's, and auto repeat's owner-quiet wait does not start. Option a: record the attempted write on a non-answer too (a leftover entry dropped for a write that may not have landed); option b: as now.
2. entity.py:392 _async_write checks only this entry's hold, not refuse_while_cluster_tested: an owner write on one cluster member while the other is under test can change what that run reads (a slave's 13050 follows the master's, wiki: installation-swo14). Option a: refuse there too, and in the export-limit path; option b: as now (doc/architecture.md says only runs are serialized).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-01: decided by the maintainer: (1) a write whose answer was lost counts as the owner's too: the field leaves the leftover snapshot and the owner-quiet period starts; the owner still sees the error. (2) While any member of a cluster runs a test that writes, every member's controls refuse with the existing held-by-test message, the export limit included (refuse_while_cluster_tested in _async_write and the export-limit path).
<!-- SECTION:NOTES:END -->
