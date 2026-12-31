---
id: T-028
title: Fault words in fault
status: Event
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-31T13:41:56Z'
field_updated_at:
  content: '2026-12-31T13:41:56.209Z'
labels:
  - inverter
  - agent
milestone: m-4
dependencies: []
priority: low
ordinal: 6000
requires:
  - "event: a reading during a real grid or battery fault"
  - "hands: the battery words through a dongle"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
See the fault words during a real fault.

*Unblocked by*: a reading during a real grid or battery fault, and the battery words through a dongle.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-31 15:00 CET: #840 (MG6RL, BARITE-H_B001.V001.P021, WiNet-S2): a grid overvoltage on 2026-12-30 (iSolarCloud fault code 2) put running_state at fault for about 3 minutes while fault_reported, any_alarm and every active_..._faults sensor stayed off or 0. An owner's report, not a diagnosis reading during the fault; the fault words through a dongle on the MG family are the question.
<!-- SECTION:NOTES:END -->
