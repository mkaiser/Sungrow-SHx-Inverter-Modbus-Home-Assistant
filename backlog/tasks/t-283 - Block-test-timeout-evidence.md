---
id: T-283
title: Block test timeout evidence
status: Ready
assignee: []
created_date: '2026-12-27T11:52:39Z'
labels:
  - diagnosis
  - agent
milestone: m-0
dependencies: []
priority: low
ordinal: 149000
workflow_history:
  - at: '2026-12-27T11:52:39Z'
    status: Ready
parent_task_id: T-313
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Keep a timeout, and a truncated frame, from becoming layout evidence in the block read test.

RawClient.read reconnects after a TimedOut exactly as after a hang-up; if the retry answers, block_test reports DROPPED ('answered only after 1 reconnect(s)'), which is in EVIDENCE, and refused_outright only vetoes details that mention a timeout, so over a cable the advice is ISOLATE although the comment above EVIDENCE says a timeout is never evidence. It needs the same pattern on every attempt and round. Fix: RawClient remembers why it last reconnected and a reconnect after a timeout is TIMED_OUT. Also raw_client raises PaddedFrame for any length != 3 + byte_count, a frame shorter than its declared count included (the padded-frames page records one 'declaring two bytes and carrying none'), which prints 'ask for 0' as the count for layout.COUNTS: raise a truncated-frame error, or Dropped, when length < 3 + body[0]. Found in the code review of 2026-12-27, T-127 (Code review round).
<!-- SECTION:DESCRIPTION:END -->
