---
id: T-264
title: Managed wallbox repair
status: Verify
assignee: []
created_date: '2026-12-25T21:42:24Z'
updated_date: '2026-12-25T22:20:17Z'
field_updated_at:
  status: '2026-12-25T22:20:17.438Z'
  labels: '2026-12-25T22:20:17.438Z'
  content: '2026-12-25T22:20:17.438Z'
labels:
  - wallbox
  - agent
milestone: m-0
dependencies: []
requires:
  - "event: the next release installed at gerd, then the wallbox repair confirmed there"
priority: medium
ordinal: 122000
workflow_history:
  - at: '2026-12-25T21:42:24Z'
    status: Ready
  - at: '2026-12-25T22:20:17Z'
    from: Ready
    status: Verify
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
A standalone wallbox capability test's leftover snapshot on a wallbox the inverter manages never restores: the inverter writes holding 21203 itself (0 A idle), so the repair's read-back of the snapshot's value never matches and it aborts with restore_failed and the generic disabled-charger text. Seen at gerd 2026-12-25 22:29 (raw note sites-preview-update-2026-12-25), snapshot of 2026-11-29: 21203 32 A, 21204 three-phase (matches). Repair and snapshot left in place.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-25 22:42 CET (save): proposed to the maintainer: on a managed wallbox, a standalone snapshot's 21203 counts as restored (the inverter owns it); waits for the maintainer's go. Uncommitted: the raw note, its source page, legacy-id-adoption.md, index.md, log.md.

2026-12-25 23:30 CET: fixed: async_put_back leaves 21203 to a managing inverter for a standalone leftover (repair and run paths), the rest put back as before; tests in tests/test_wallbox_repairs.py; wiki capability-test-restore. Verify: after the next release at gerd, the repair's confirm takes the issue down.
<!-- SECTION:NOTES:END -->
