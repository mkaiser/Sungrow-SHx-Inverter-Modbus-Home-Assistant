---
id: T-288
title: Documented engine and dongles
status: Ready
assignee: []
created_date: '2026-12-27T12:21:17Z'
updated_date: '2026-12-28T00:09:41Z'
field_updated_at:
  content: '2026-12-28T00:09:41.657Z'
labels:
  - capability-test
  - agent
milestone: m-0
dependencies: []
parent_task_id: T-313
priority: medium
ordinal: 144000
workflow_history:
  - at: '2026-12-27T12:21:18Z'
    status: Ready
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

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Decided by the maintainer on 2026-12-27. (a), no transport needed. documented.py: after any stop attempt, refused or not, go through _ensure_running (it sends the start word and returns at the first running sample; on a device that never stopped that is one harmless write); stopped_at and touched are cleared only once it was seen running. The verdict of a refused stop stays REFUSED. _send treats model.SETTLES_NOTHING (a 0x04 through a dongle) as DROPPED, not REFUSED. tests/test_documented_capability_test.py pins today's behaviour and changes with it; the wiki's capability-test-restore page then holds for the documented engine too. Not decided here: whether a WiNet-S caches an SG's 5006-5008 (unmeasured); the readback trust stays as is.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-28 00:55 CET: implemented as decided: after a refused stop _ensure_running, the control leaves touched only once seen running, verdict stays REFUSED; _send takes model.SETTLES_NOTHING as DROPPED. Four tests replace the pinned one; wiki capability-test-restore. Gate running.

2026-12-28 01:10 CET: the full gate found one failure: an iHomeManager refuses 8031 with 0x04 while 8028 is off, and a follow-up check hangs on that REFUSED. So 0x04 is a lost answer only where a dongle can stand between: Table.own_failure_answer, set for the iHomeManager (a deviation from the decision's wording, for the maintainer to see). After it: 14961 others had passed, the three affected test files pass (119), make quick green. Done.
<!-- SECTION:NOTES:END -->
