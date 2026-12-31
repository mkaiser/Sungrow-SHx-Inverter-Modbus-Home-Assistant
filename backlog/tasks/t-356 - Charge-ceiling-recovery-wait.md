---
id: T-356
title: Charge ceiling recovery wait
status: Verify
assignee: []
created_date: '2026-12-31T13:41:50Z'
updated_date: '2026-12-31T22:52:23Z'
field_updated_at:
  content: '2026-12-31T22:52:23.290Z'
  status: '2026-12-31T22:52:23.289Z'
labels:
  - capability-test
  - agent
milestone: m-0
dependencies: []
requires:
  - 'event: an extended run on the MG6RL (#786) with 1.2.0b1 or later'
priority: medium
type: enhancement
ordinal: 207000
workflow_history:
  - at: '2026-12-31T13:41:51Z'
    status: Ready
  - at: '2026-12-31T22:52:23Z'
    from: Ready
    status: Verify
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Give the charge ceiling check a recovery wait long enough for an MG6RL. In both of AndreSteynPersonal's extended runs (#786, anon-985102) charging stopped at the ceiling (514 W and 497 W to 0 W) and came back about a minute after the ceiling was lifted, later than the check waits (effects_bracket.py, the recovery sleep), so it read INCONCLUSIVE. Measure the wait from the two run files; a minor release (1.2.0), revision bump.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-31 16:05 CET: measured twice on the MG6RL: -2.json charge ceiling 514 W -> 0 W during, 0 W after; -3.json 497 W -> 0 W, 0 W after; both 'the input drifted'. The owner saw charging resume about a minute after the ceiling was lifted (#786). Next: the recovery sleep in effects_bracket.py (line ~223) against about 60 s plus margin.

2026-12-31 23:52 CET: written. After the ceiling is put back the check waits up to 120 s (CEILING_RECOVERY) until the charge is back, only where it had stopped; the time is added to the behavioural budget; charge ceiling is at revision 5. SH10T, SH15T and SH25T runs lost the check the same way; how long they need is not measured. Next: the MG6RL owner's extended run on 1.2.0b1.
<!-- SECTION:NOTES:END -->
