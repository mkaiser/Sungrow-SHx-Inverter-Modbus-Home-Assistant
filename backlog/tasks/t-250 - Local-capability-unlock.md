---
id: T-250
title: Local capability unlock
status: Verify
assignee: []
created_date: '2026-12-23T14:22:01Z'
updated_date: '2026-12-24T12:07:50Z'
field_updated_at:
  status: '2026-12-24T12:07:50.913Z'
  labels: '2026-12-23T14:29:35.236Z'
  content: '2026-12-23T15:19:31.404Z'
labels:
  - capability-test
  - agent
milestone: m-0
dependencies: []
priority: high
ordinal: 112000
workflow_history:
  - at: '2026-12-23T14:22:01Z'
    status: Ready
  - at: '2026-12-23T14:22:18Z'
    from: Ready
    status: WIP
  - at: '2026-12-24T12:07:50Z'
    from: WIP
    status: Verify
requires:
  - "event: a contributor's extended test confirms a control on a firmware no release lists"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Ask for the extended test everywhere; unlock a control on the inverter whose own capability test watched it work (capability_test.unlock); the notice after a run says what makes the document worth sending (seen_firmware.py).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-23 15:21 CET. Done and committed locally (unpushed): text batch (terminal Enter runs the test, #786 issue/README ask for the extended test) and the dashboard hint (capabilities.awaiting_test, labels.CONTROLS, #786 link). Uncommitted, gate running (make check > /tmp/check-u.log): capability_test/unlock.py, resolve/grant(confirmed_here), device.confirmed_here, setup grant in __init__.py, coordinator reload when no run and auto repeat off, DiagnosisRunner._async_follow_confirmations/_worth_sending/KEPT_STATES, entity attribute confirmed_on_this_inverter, diagnostics field, websocket UNLOCKABLE filter, generate_seen_firmware.py + seen_firmware.py (Makefile GENERATORS), notice texts (strings.json, german_texts.json, make gen), tests test_capability_unlock.py and test_capability_unlock_ha.py, docs (architecture Decisions, AGENTS.md rule + do-not-hand-edit, README, diagnosis-issue, device-diagnosis/README, dashboard_diagnosis), wiki firmware-gating + log. Next: read /tmp/check-u.log; when green commit those paths plus this task with .agents/tools/commit.py; ask the maintainer before any push; then a release so #813 and #817 get their fixes.

2026-12-23 15:48 CET. Committed 4d74d30 after a green gate (14076 passed); pushed 404dd89..4d74d30 with the maintainer's leave. Next: release 1.0.2 (release skill), waiting on the maintainer's choice whether PR #818 (link-back after a silent block) goes in first: it merges cleanly on main and the device, capability and prober tests pass with it; CI needs the maintainer's approval. Then verify local unlock on a contributor's first real run.

2026-12-23 16:19 CET. Released in 1.0.2 (tag v1.0.2, ad82e5b; PyPI and GitHub release, pin-check green), with PR #818 squash-merged as ccf90ee after its CI. Left: verify on a contributor's first real extended test that confirms a control on an unlisted firmware. Replies for #813 and #817 in tmp/replies.md now name 1.0.2.
<!-- SECTION:NOTES:END -->
