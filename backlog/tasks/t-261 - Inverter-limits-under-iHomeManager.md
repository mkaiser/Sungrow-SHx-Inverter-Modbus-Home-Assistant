---
id: T-261
title: Inverter limits under iHomeManager
status: Ready
assignee: []
created_date: '2026-12-24T12:07:32Z'
updated_date: '2026-12-24T12:07:49Z'
field_updated_at:
  content: '2026-12-24T12:07:49.621Z'
labels:
  - ihomemanager
  - agent
milestone: m-4
dependencies: []
priority: low
ordinal: 121000
workflow_history:
  - at: '2026-12-24T12:07:32Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Find out whether an iHomeManager switches the inverter's own feed-in limitation (13087) back off, and say so at that switch.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-24 13:07 CET. From #817 (s-wolfgang, SH25T on P073 under an iHomeManager, 1.0.3): the export limit is now written correctly, but the inverter's feed-in limitation switch turns itself off again after a short time; the owner suspects the iHomeManager. One report, not measured. If it holds, the limit belongs on the iHomeManager (8028, 8031), and the inverter's switch should say so.

2026-12-24 13:07 CET. Related: T-186 (Load under external EMS), the readings under the same manager.
<!-- SECTION:NOTES:END -->
