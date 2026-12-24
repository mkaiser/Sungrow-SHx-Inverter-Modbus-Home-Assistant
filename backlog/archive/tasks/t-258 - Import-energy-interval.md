---
id: T-258
title: Import energy interval
status: Done
assignee:
  - '@claude'
created_date: '2026-12-24T12:07:30Z'
updated_date: '2026-12-24T12:46:54Z'
field_updated_at:
  status: '2026-12-24T12:46:54.687Z'
  assignee: '2026-12-24T12:28:17.490Z'
  content: '2026-12-24T12:46:54.687Z'
labels:
  - integration
  - agent
milestone: m-0
dependencies: []
priority: low
ordinal: 118000
workflow_history:
  - at: '2026-12-24T12:07:31Z'
    status: Ready
  - at: '2026-12-24T12:28:17Z'
    from: Decision
    status: WIP
  - at: '2026-12-24T12:46:54Z'
    from: WIP
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide whether the daily and total imported energy (13036, 13037) are polled faster than every 600 s, for hourly peak shaving.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-24 13:07 CET. Asked by Korsberg on #786 (2026-12-24): at 10 kW of import about 1.7 kWh pass between two readings; the owner set the slowest interval to 10 s, which speeds up every other block of that tier. Options: (1) move the import and export energy (13036-13046) to the 60 s tier, one more read a minute for everybody; (2) leave it, and point to Home Assistant's integral helper over the import power, which is polled every 10 s; (3) an interval per sensor. Recommended: (1): one block a minute, about 0.17 kWh between readings at 10 kW. Not (3): a read is a block, not a sensor.

2026-12-24 13:28 CET. Decided by the maintainer: option 1, the import and export energy every 60 s.

2026-12-24 13:46 CET. The whole energy block 13002-13046 moved to the medium tier (InverterEnergyInput), not import and export alone: consumption is computed from all of them, and counters of different age make it fall and rise. State of health moved into medium_input, whose read already spanned it. For the release notes: a user who set the medium group to never loses the energy sensors, one who set only the slowest to never gains them.
<!-- SECTION:NOTES:END -->
