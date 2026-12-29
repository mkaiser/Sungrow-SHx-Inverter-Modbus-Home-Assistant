---
id: T-335
title: Daily register runs ahead
status: Verify
assignee:
  - '@claude'
created_date: '2026-12-29T14:31:29Z'
updated_date: '2026-12-29T14:35:48Z'
field_updated_at:
  content: '2026-12-29T14:35:21.108Z'
  status: '2026-12-29T14:35:48.447Z'
labels:
  - inverter
  - agent
milestone: m-0
dependencies: []
priority: high
ordinal: 186000
workflow_history:
  - at: '2026-12-29T14:31:29Z'
    status: WIP
  - at: '2026-12-29T14:35:48Z'
    from: WIP
    status: Verify
requires:
  - "event: musialczyk (#832) sees the day's export right on a release with it"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Count the day from the total sooner where a daily grid register rises while its total stands (#832).

On musialczyk's SH15T (P073, WiNet-S2, a proxy) daily export (13045) rose to 1.7 kWh overnight with total export standing, then stood while the total rose. grid_day.py takes that lead for keeping up, so it takes over only after 2 kWh of export.
- A lead is no credit: the comparison starts again wherever the daily register is ahead.
- A day on which it ran ahead is no day it kept up.
- A register whose total never counts keeps its own figure: a lead alone replaces nothing.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-29 15:35 CET: built in grid_day.py; replayed with synthetic values, the reported case is counted from the total after 1.0 kWh instead of 2.0, and stays so the days after. Why the register rises without export is unknown. Left: a release, then musialczyk (#832) sees the day's export right.
<!-- SECTION:NOTES:END -->
