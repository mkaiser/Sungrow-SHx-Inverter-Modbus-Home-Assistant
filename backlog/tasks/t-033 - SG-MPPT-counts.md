---
id: T-033
title: SG MPPT counts
status: Hands
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-03T17:48:10Z'
labels:
  - inverter
  - agent
milestone: m-4
dependencies: []
priority: low
ordinal: 11000
requires:
  - "hands: a daylight diagnosis or a recording of any other SG (devices-wanted, row 9)"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Verify `MPPT_COUNTS` for SGs beyond the SG5.0RS, SG10RT, SG15RT and SG15RT-P2 (the SG15RT's 2 measured across a recorded day, 9d79dcb).

*Unblocked by*: a daylight diagnosis or a recording of any other SG (devices-wanted, row 9).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-03 18:50 CET: nicklas-la's recorded day measured the SG15RT's two trackers (MPPT3-12 at 0 all day); no code change. Other SG models still unmeasured.
<!-- SECTION:NOTES:END -->
