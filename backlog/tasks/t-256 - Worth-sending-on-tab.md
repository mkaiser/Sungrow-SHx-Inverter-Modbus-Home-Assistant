---
id: T-256
title: Worth sending on tab
status: Verify
assignee:
  - '@claude'
created_date: '2026-12-24T10:03:53Z'
updated_date: '2026-12-24T11:28:46Z'
field_updated_at:
  status: '2026-12-24T10:21:08.043Z'
  content: '2026-12-24T11:28:46.290Z'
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
requires:
  - "event: a diagnosis run on a real Home Assistant with this release"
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

2026-12-24 11:51 CET. Seen on a scratch HA (:8127, simulator, now stopped; config /tmp/ha-t256, shot script /tmp/t256_shot.py, injects sample reasons over the websocket; images /tmp/t256-shots). Committed as c8d4fbe, not pushed. Found: (1) with 'hidden' as the only reason (read-only run, known firmware) the tab gives no advice, since tests.js filters it out; (2) worth_unlocked says 'them' for one control, and the grey 'known' line sits too close to the divider and the note above; (3) the advice needs document_url, so it does not outlast a Home Assistant restart, only a dismissed notice. Proposed to the maintainer, awaiting their answer: a line for case 1 ('known, this read-only run shows nothing new; an extended test would tell more'), wording and spacing for case 2, then make check and a local commit; hold the push until then. No uncommitted files of this task but this note.

2026-12-24 12:04 CET. Done: the advice is a box with a headline (send: framed and tinted; no need: plain); a line for 'hidden' alone; 'is welcome' gone from tab, notice and docs. Seen on a scratch HA in en light and de dark; make check green. Committed locally on top of c8d4fbe, not pushed. Next: the maintainer's go for the push; Verify on a real Home Assistant.

2026-12-24 12:21 CET. In 1.0.5: 5f59e1b pushed to main with tag v1.0.5 (the maintainer's go). Running: release.yml run 51574384901 and validate 51574385197. Next: when both are green, make pin-check and gh release view v1.0.5; then Verify on a real Home Assistant with 1.0.5. Uncommitted: this note.

2026-12-24 12:28 CET. Released in 1.0.5: release and validate runs green, GitHub release up, pin-check green against PyPI. Left: see the advice box on a real Home Assistant with 1.0.5.
<!-- SECTION:NOTES:END -->
