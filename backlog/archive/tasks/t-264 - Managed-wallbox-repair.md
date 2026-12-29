---
id: T-264
title: Managed wallbox repair
status: Done
assignee: []
created_date: '2026-12-25T21:42:24Z'
updated_date: '2026-12-29T08:49:49Z'
field_updated_at:
  status: '2026-12-29T08:49:49.402Z'
  labels: '2026-12-25T22:20:17.438Z'
  content: '2026-12-29T08:49:49.402Z'
labels:
  - wallbox
  - agent
milestone: m-0
dependencies: []
priority: medium
ordinal: 122000
workflow_history:
  - at: '2026-12-25T21:42:24Z'
    status: Ready
  - at: '2026-12-25T22:20:17Z'
    from: Ready
    status: Verify
  - at: '2026-12-29T08:49:49Z'
    from: Verify
    status: Done
requires:
  - "event: the next release installed at gerd, then the wallbox repair confirmed there"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
A standalone wallbox capability test's leftover snapshot on a wallbox the inverter manages never restores: the inverter writes holding 21203 itself (0 A idle), so the repair's read-back of the snapshot's value never matches and it aborts with restore_failed and the generic disabled-charger text. Seen at gerd 2026-12-25 22:29 (raw note sites-preview-update-2026-12-25), snapshot of 2026-11-29: 21203 32 A, 21204 three-phase (matches). Repair and snapshot left in place.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-25 22:42 CET (save): proposed to the maintainer: on a managed wallbox, a standalone snapshot's 21203 counts as restored (the inverter owns it); waits for the maintainer's go. Uncommitted: the raw note, its source page, legacy-id-adoption.md, index.md, log.md.

2026-12-25 23:30 CET: fixed: async_put_back leaves 21203 to a managing inverter for a standalone leftover (repair and run paths), the rest put back as before; tests in tests/test_wallbox_repairs.py; wiki capability-test-restore. Verify: after the next release at gerd, the repair's confirm takes the issue down.

2026-12-26 12:40 CET: on gerd with v1.0.8 the fix fires (log: output current left to the managing inverter), but the repair still aborts restore_refused: the snapshot's phase setpoint 21204 (raw 0) was written without error and did not read back. The inverter owns 21204 too on a managed wallbox. Proposed: extend the exemption to PHASE_SETPOINT (release 1.0.9); asked the maintainer. Snapshot carried over to the new entry (01MAS0PE...), repair open. Raw: .wiki/raw/gerd-preview-switch-2026-12-26.md

2026-12-26 13:45 CET save: exemption extended to the phase setpoint (INVERTER_OWNED = OUTPUT_CURRENT, PHASE_SETPOINT) in custom_components/sungrow_modbus/wallbox_capability_test.py; tests updated/added in tests/test_wallbox_repairs.py (12 pass); device-wallbox wiki page notes 21204. Gate running (/tmp/claude-sites/gate7.log); then commit; release 1.0.9 and push wait for the maintainer. gerd's inverter diagnosis mode set to read_only (no run had started).

2026-12-26 15:12 save: gate7 green except the expected untracked-raw failure (14533 passed). Commit blocked by the pre-commit hook: another session's uncommitted capabilities.py/document_probes.py make doc/firmware_support.md stale. Ready to commit with /tmp/claude-sites/msg5.txt and the file list (wallbox_capability_test.py, test_wallbox_repairs.py, wiki device-wallbox/index/log/two sources/two raw notes, influx guide, both skills, T-052 (Preview users handover), T-264 (Managed wallbox repair)). 1.0.9 was released by another session without this fix: it goes into the next release.

2026-12-29 09:50 CET: proven at gerd's on 1.0.11, 2026-12-28 17:19: the wallbox repair confirmed once and closed, no wallbox setting changed (T-323 (Wallbox run link)). The rule is on the wiki pages device-wallbox and capability-test-restore. Archived.
<!-- SECTION:NOTES:END -->
