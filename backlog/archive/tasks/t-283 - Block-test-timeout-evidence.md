---
id: T-283
title: Block test timeout evidence
status: Done
assignee: []
created_date: '2026-12-27T11:52:39Z'
updated_date: '2026-12-28T05:03:18Z'
field_updated_at:
  status: '2026-12-28T05:03:18.076Z'
  content: '2026-12-28T05:03:18.076Z'
labels:
  - diagnosis
  - agent
milestone: m-0
dependencies: []
parent_task_id: T-313
priority: low
ordinal: 149000
workflow_history:
  - at: '2026-12-27T11:52:39Z'
    status: Ready
  - at: '2026-12-28T05:03:18Z'
    from: Ready
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Keep a timeout, and a truncated frame, from becoming layout evidence in the block read test.

RawClient.read reconnects after a TimedOut exactly as after a hang-up; if the retry answers, block_test reports DROPPED ('answered only after 1 reconnect(s)'), which is in EVIDENCE, and refused_outright only vetoes details that mention a timeout, so over a cable the advice is ISOLATE although the comment above EVIDENCE says a timeout is never evidence. It needs the same pattern on every attempt and round. Fix: RawClient remembers why it last reconnected and a reconnect after a timeout is TIMED_OUT. Also raw_client raises PaddedFrame for any length != 3 + byte_count, a frame shorter than its declared count included (the padded-frames page records one 'declaring two bytes and carrying none'), which prints 'ask for 0' as the count for layout.COUNTS: raise a truncated-frame error, or Dropped, when length < 3 + body[0]. Found in the code review of 2026-12-27, T-127 (Code review round).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-28 06:03 CET: done. RawClient counts the reconnects a timeout had a part in (after_timeout, counts()); block_test.attempt reports a read that answered after one as timed out. A frame shorter than it declares is raw_client.TruncatedFrame, reported as a rejected frame without a count. Gate: exit 0, 15102 passed. Not run on hardware.
<!-- SECTION:NOTES:END -->
