---
id: T-260
title: Charger mode through iHomeManager
status: Ready
assignee: []
created_date: '2026-12-24T12:07:31Z'
labels:
  - ihomemanager
  - agent
milestone: m-4
dependencies: []
priority: medium
ordinal: 120000
workflow_history:
  - at: '2026-12-24T12:07:32Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Find out whether writing the iHomeManager's charger mode (8048) changes what the wallbox does, and offer it as a control if so.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-24 13:07 CET. From #816 (s-wolfgang: SH25T, SBH250, iHomeManager, AC22E-01 on the LAN): the owner changed the charging mode through 8048 with their own YAML, and offers to test. Not measured by us. The capability test leaves 8048-8050 alone on purpose (T-120 (iHomeManager capability test): it interrupts a car), so a check needs its own permission, off by default. Next: draft the question to the owner (what was written, what the car did), then plan the check: write another mode, watch 8048 and the wallbox's 21203, put it back.
<!-- SECTION:NOTES:END -->
