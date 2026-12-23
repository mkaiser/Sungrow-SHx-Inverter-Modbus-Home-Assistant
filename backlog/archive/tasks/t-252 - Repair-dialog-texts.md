---
id: T-252
title: Repair dialog texts
status: Done
assignee:
  - '@claude'
created_date: '2026-12-23T16:45:08Z'
updated_date: '2026-12-23T22:10:40Z'
field_updated_at:
  status: '2026-12-23T22:10:40.084Z'
  assignee: '2026-12-23T21:55:21.452Z'
  content: '2026-12-23T22:10:40.084Z'
labels:
  - capability-test
  - agent
milestone: m-0
dependencies: []
priority: low
ordinal: 114000
workflow_history:
  - at: '2026-12-23T16:45:08Z'
    status: Ready
  - at: '2026-12-23T21:55:21Z'
    from: Ready
    status: WIP
  - at: '2026-12-23T22:10:40Z'
    from: WIP
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Fix two faults in the capability-test repair texts: capability_test_unfinished's confirm step lists {registers} twice, and not_restored's lines are built in English only ('should be ...') in every language.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-23 22:10 UTC: done. capability_test_unfinished's confirm lists the registers once; not_restored's lines are values only and the description says each carries the value it should go back to. Gate green.
<!-- SECTION:NOTES:END -->
