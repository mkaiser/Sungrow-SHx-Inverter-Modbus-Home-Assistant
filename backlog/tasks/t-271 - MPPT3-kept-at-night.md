---
id: T-271
title: MPPT3 kept at night
status: Verify
assignee:
  - '@mppt3-session'
created_date: '2026-12-27T10:16:55Z'
updated_date: '2026-12-29T02:33:41Z'
field_updated_at:
  status: '2026-12-27T10:27:46.172Z'
  assignee: '2026-12-27T10:17:14.596Z'
  content: '2026-12-29T02:33:41.085Z'
labels:
  - inverter
  - agent
milestone: m-0
dependencies: []
priority: high
ordinal: 127000
workflow_history:
  - at: '2026-12-27T10:16:55Z'
    status: Ready
  - at: '2026-12-27T10:17:14Z'
    from: Ready
    status: WIP
  - at: '2026-12-27T10:27:46Z'
    from: WIP
    status: Verify
requires:
  - "event: a release with it, then an SH-T owner from #831 reloads after dark and MPPT3 stays"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Keep an MPPT3/MPPT4 capability once the inverter has shown it carrying a string, so a restart after dark no longer drops its entities until sunrise (#831).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-27 11:25 CET: cause (#831 diagnostics, /tmp only): the 1.0.9 update reloaded after dark, MPPT3 read 0 V/0 A, ZERO_MEANS_ABSENT denied it; not a 1.0.9 code change. Fix: capabilities.KEPT_ONCE_SEEN (MPPT3, MPPT4), probe(read, seen), device.seen; custom_components/sungrow_modbus/seen_trackers.py keeps a granted tracker in entry.data[seen_trackers] (excluded from build_inputs, no reload). Tests: tests/test_seen_trackers.py, tests/test_capabilities.py; targeted 70 passed. Entries that never saw MPPT3 since this version still wait for the first daylight setup. Next: make check, commit, wiki log.

2026-12-27 11:28 CET: make check exit 0 (14582 passed, 1 skipped). Committed. Verify: after a release, an owner from #831 reloads after dark and MPPT3 stays.

2026-12-27 11:45 CET: committed 9b52213, not pushed; waits on a release and an owner's reload after dark (requires).

2026-12-29 03:40 CET: two SH20T owners in #831 updated from 1.0.8 to 1.0.11 after dark and MPPT3 was missing again: the kept list starts empty. seen_trackers.async_recall now also takes in the trackers the saved plausibility readings (TrackerCheck.live) watched, whatever firmware they were saved under. In 1.0.12. Verify: an owner from #831 updates after dark and MPPT3 is there.
<!-- SECTION:NOTES:END -->
