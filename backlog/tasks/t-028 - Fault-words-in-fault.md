---
id: T-028
title: Fault words in fault
status: Event
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-31T22:52:24Z'
field_updated_at:
  content: '2026-12-31T22:52:24.397Z'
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

2026-12-31 22:48 CET (issue review): cheap part, needs no fault: fault_reported (hybrid_inverter/derived.py) looks at the fault words only, so it stayed off while 13000 read 0x5500 Fault (#840). Proposed: on as well while 13000 reads Fault; the named words stay as they are.

2026-12-31 23:52 CET: Fault reported is now on as well while 13000 reads Fault (0x5500 or 0x0100), in the next release (1.2.0b1). Still open: why the fault words stayed 0 on the MG6RL.
<!-- SECTION:NOTES:END -->
