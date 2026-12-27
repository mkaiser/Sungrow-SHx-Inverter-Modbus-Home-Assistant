---
id: T-288
title: Documented engine and dongles
status: Decision
assignee: []
created_date: '2026-12-27T12:21:17Z'
labels:
  - capability-test
  - agent
milestone: m-1
dependencies: []
priority: medium
ordinal: 144000
workflow_history:
  - at: '2026-12-27T12:21:18Z'
    status: Ready
parent_task_id: T-313
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide whether the documented capability test (SG, iHomeManager) learns the transport, as the hybrid's engine did.

documented.py takes a refused stop as 'nothing to undo': stopped_at cleared, the control out of touched, no start sent. An SG behind a WiNet-S whose busy dongle answers 0x04 to a stop it carried out then stays stopped with code 3, the snapshot removed, no repair; the restore page says a stop refused through a dongle still gets its start, and the hybrid's _restart does that. tests/test_documented_capability_test.py pins the current behaviour. Wider: its MATCH/OFF_BY readback, _moved_meanwhile and _restore_one's 'holds the original whatever the write said' trust a readback the hybrid engine treats as a dongle's cache; whether a WiNet-S caches an SG's 5006-5008 is unmeasured. Also low: a start/stop SKIPPED for 'not the start word' is recorded tried=False, so such an SG would be awaited without end. Found in the code review of 2026-12-27, T-127 (Code review round).

Options:
(a) After any stop attempt go through _ensure_running (it returns at the first running sample), and treat SETTLES_NOTHING as DROPPED in _send: no transport needed.
(b) Give the engine the transport (6100) and judge refusals and readbacks by it, as the hybrid's does.
(c) Leave it and record on the wiki why an SG's dongle is trusted.
<!-- SECTION:DESCRIPTION:END -->
