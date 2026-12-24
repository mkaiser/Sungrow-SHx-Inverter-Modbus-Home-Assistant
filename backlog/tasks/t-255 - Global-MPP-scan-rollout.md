---
id: T-255
title: Global MPP scan rollout
status: Hands
assignee: []
created_date: '2026-12-24T09:48:34Z'
updated_date: '2026-12-24T14:10:11Z'
field_updated_at:
  content: '2026-12-24T14:10:11.074Z'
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

2026-12-24 11:40 CET: watched by hand at bar12 (P023, cable and WiNet-S), fwitten master and slave (P023) and gerd (P022); every one swept (wiki raw: global-mpp-scan-sites-2026-12-24). P020, P022 and P023 are in CONFIRMED_ON_FIRMWARE. Left: other SH-RT firmware, SH-T, SH-RS, and a scan with the battery moving.

2026-12-24 11:58 CET: committed in 27961f6 (not pushed). Next: a watched scan on another firmware or family, and one with the battery charging or discharging hard.

2026-12-24 15:10 CET. Released in 1.0.5: 4ab0b9e and 27961f6 are in tag v1.0.5, and the wheel on PyPI and the button in the integration carry it for P020, P022 and P023 (checked).
<!-- SECTION:NOTES:END -->
