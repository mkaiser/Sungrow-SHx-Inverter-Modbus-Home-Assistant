---
id: T-255
title: Global MPP scan rollout
status: Hands
assignee: []
created_date: '2026-12-24T09:48:34Z'
updated_date: '2026-12-24T10:03:35Z'
field_updated_at:
  content: '2026-12-24T10:03:35.979Z'
labels:
  - capability-test
  - person
milestone: m-4
dependencies: []
priority: low
ordinal: 115000
workflow_history:
  - at: '2026-12-24T09:48:35Z'
    status: Ready
requires:
  - "hands: an extended capability test in daylight on each firmware"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Add each firmware on which a capability test confirmed the global MPP scan to CONFIRMED_ON_FIRMWARE, so the button reaches every user there (#819).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-24 CET: the button (register 30230) and the capability test's *global MPP scan* check ship gated by GLOBAL_MPP_SCAN_CONTROL with no firmware confirmed; a device's own confirmed run unlocks it there. Watched by hand and by the check on the maintainer's SH10RT, P020 (wiki: register-30230). Whether P020 goes in now is the maintainer's call; other firmware waits for contributors' extended tests.

2026-12-24 10:50 CET: implementation in the worktree, uncommitted (registers.py, capabilities.py, writes.py, naming.py, capability_test/effects_scan.py and siblings, tests/test_global_mpp_scan.py, generated files, wiki register-30230 and mkaiser-global-mpp-scan-2026-12-24). Gate running: make check > /tmp/makecheck.log. Next: read its exit, commit together with jusmop's ingest (shared generated files) via .agents/tools/commit.py.

2026-12-24 11:05 CET: committed in 4ab0b9e (not pushed); doc/capability_tests.md row added at close. Open: whether P020 joins CONFIRMED_ON_FIRMWARE now, the maintainer's call.
<!-- SECTION:NOTES:END -->
