---
id: T-235
title: Slow forced charge
status: Verify
assignee: []
created_date: '2026-12-21T12:56:18Z'
updated_date: '2026-12-21T12:56:36Z'
field_updated_at:
  status: '2026-12-21T12:56:36.282Z'
  content: '2026-12-21T12:56:36.282Z'
labels:
  - capability-test
  - agent
milestone: m-0
dependencies: []
priority: high
ordinal: 98000
workflow_history:
  - at: '2026-12-21T12:56:18Z'
    status: Ready
  - at: '2026-12-21T12:56:36Z'
    from: Ready
    status: Verify
requires:
  - "event: a forced charge from a discharging battery on an SH-T on P071, on the release that carries this"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
The capability test's forced charge and discharge wait for the battery and read the command back before they say that nothing happened.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-21 CET: found in oligraf's SH25T run (.wiki/wiki/sources/sh25t-b000v000p071-3p-oliver-graf-anon-11291759090-battery-sbh400-meter-direct-lan-2-summary.md): 0 W from 8 to 28 s after a 1250 W forced charge, filed as NO_EFFECT, which is never asked again. Built: FORCED_START_WAIT (60 s), 13050 and 13051 read back before NO_EFFECT, revisions forced charge 3 and forced discharge 4, so every house measures both once more. Tests in tests/test_capability_test_judging.py, on mocks only. Whether the battery is slow or the command was lost is open; the next such run says which. Not pushed, not released.
<!-- SECTION:NOTES:END -->
