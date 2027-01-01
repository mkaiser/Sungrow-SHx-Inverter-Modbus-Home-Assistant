---
id: T-358
title: MG6RL schedule map
status: Hands
assignee: []
created_date: '2026-12-31T13:41:53Z'
updated_date: '2027-01-01T12:12:27Z'
field_updated_at:
  content: '2027-01-01T12:12:27.779Z'
labels:
  - inverter
  - person
milestone: m-4
dependencies: []
priority: low
type: feature
ordinal: 209000
workflow_history:
  - at: '2026-12-31T13:41:55Z'
    status: Ready
requires:
  - "hands: Sungrow's Modbus document for the MG family"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Map the MG6RL's six charge/discharge periods (charge or allow discharge, start, end, target SoC, max power, weekday switches) and the battery settings asked for in #840 (type, Ah, currents, constant and trickle voltage, the overvoltage recovery threshold), from Sungrow's document for the MG family; until that document is here, nothing is mapped (AGENTS.md: a map starts from the manufacturer's document). Also in #840: MPPT2 reads about 18 W with nothing connected.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-31 22:48 CET (issue review): MPPT2 is not idle by day: anon-985102's two runs of 2026-12-31 read 6.3 A at 297.4 V and 6.9 A at 294.9 V on it, and both trackers together make the total DC power (3374 + 2035 W against 5466 W). #840 says nothing is connected there; asked in the draft. At night 0.1 A at 188.8 V, the last digit of the current.

2027-01-01 13:15 CET: the owner's record (#786) shows 33214 following some of the app's periods (80, 75, 70, 95) while 33208 stays 85 and the window 00:00-24:00, so the six periods live elsewhere. MPPT2's 6 A was a string (owner); the 18 W was the evening before, unconnected.
<!-- SECTION:NOTES:END -->
