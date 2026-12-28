---
id: T-324
title: Auto repeat without end
status: Done
assignee: []
created_date: '2026-12-28T12:37:08Z'
updated_date: '2026-12-28T14:06:48Z'
field_updated_at:
  content: '2026-12-28T14:06:48.825Z'
  status: '2026-12-28T14:06:48.825Z'
labels:
  - diagnosis
  - agent
milestone: m-0
dependencies: []
priority: high
ordinal: 179000
workflow_history:
  - at: '2026-12-28T12:37:09Z'
    status: Ready
  - at: '2026-12-28T14:06:48Z'
    from: Ready
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Auto repeat can go on for ever, writing to the inverter every 5 to 60 minutes: a check a run skips does not count as a try, so one that no run at this device can settle stays due. On an SH-T that is the forced-charging window (33208 refuses its own word) and, where the held value is outside what the device takes back, the upper bound of 33048. Seen at an SH15T on P073 (#786, wiki source sh15t-b000v000p073-3p-tobi-...-summary); fed that document's block, ledger.due names both in every state of the house. Fix: a skip whose reason lies in the device is marked UNCURABLE or counted as a try, with a test that a ledger of such skips ends auto repeat.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-28 14:00 CET: built, uncommitted: a refusal of 33208 by both function codes is a row (a try) and no longer a note; one Start begins at most continuous.MAX_STARTS (10) runs for a check that stays open. The full gate is running (/tmp/gate.log).

2026-12-28 14:14: the start limit drops only a check that used up its starts, not every name outside the waiting list.

2026-12-28 14:43 CET: committed as cdfe416 and pushed with v1.0.11; done once the release is out.

2026-12-28 15:06 CET: released in 1.0.11.
<!-- SECTION:NOTES:END -->
