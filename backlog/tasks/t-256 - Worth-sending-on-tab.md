---
id: T-256
title: Worth sending on tab
status: Verify
assignee:
  - '@claude'
created_date: '2026-12-24T10:03:53Z'
updated_date: '2026-12-24T10:21:08Z'
field_updated_at:
  content: '2026-12-24T10:21:08.043Z'
  status: '2026-12-24T10:21:08.043Z'
requires:
  - "event: a diagnosis run on a real Home Assistant with this release"
labels:
  - diagnosis
  - agent
milestone: m-0
dependencies: []
priority: medium
ordinal: 116000
workflow_history:
  - at: '2026-12-24T10:03:54Z'
    status: WIP
  - at: '2026-12-24T10:21:08Z'
    from: WIP
    status: Verify
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Show on the Diagnosis tab, beside the send link, whether the last diagnosis is worth sending and why (the same judgement as the finished notice).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
1. DiagnosisRunner.worth_sending: the notice's reasons as data, unlocked taken from the kept runs when no run just finished.
2. ws_results field worth_sending; tests.js shows them above the links (hidden has its own note).
3. Texts en/de in shared.js; tests in test_capability_unlock_ha.py and test_websocket.py; docs dashboard_diagnosis.md, architecture.md.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-24 11:09 CET. Built: diagnosis.py (worth_sending, _worth_sending renders it), websocket.py, frontend/tests.js + shared.js, tests, docs. Targeted tests green. Running: make check > /tmp/check-t256.log. Next: when green, commit those paths + this task with .agents/tools/commit.py; status Verify (check on a real Home Assistant's Diagnosis tab).

2026-12-24 11:21 CET. make check green (14215 passed). Also: DeviceDiagnosisRunner.worth_sending returns [] (iHomeManager/Logger tab), notice keys in a literal table _NOTICE_OF (test_flow_texts). Committed locally, not pushed. Verify: the Diagnosis tab on a real Home Assistant after a run shows the reasons above the links, in en and de.
<!-- SECTION:NOTES:END -->
