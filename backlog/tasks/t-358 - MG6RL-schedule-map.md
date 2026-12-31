---
id: T-358
title: MG6RL schedule map
status: Hands
assignee: []
created_date: '2026-12-31T13:41:53Z'
labels:
  - inverter
  - person
milestone: m-4
dependencies: []
requires:
  - "hands: Sungrow's Modbus document for the MG family"
priority: low
type: feature
ordinal: 209000
workflow_history:
  - at: '2026-12-31T13:41:55Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Map the MG6RL's six charge/discharge periods (charge or allow discharge, start, end, target SoC, max power, weekday switches) and the battery settings asked for in #840 (type, Ah, currents, constant and trickle voltage, the overvoltage recovery threshold), from Sungrow's document for the MG family; until that document is here, nothing is mapped (AGENTS.md: a map starts from the manufacturer's document). Also in #840: MPPT2 reads about 18 W with nothing connected.
<!-- SECTION:DESCRIPTION:END -->
