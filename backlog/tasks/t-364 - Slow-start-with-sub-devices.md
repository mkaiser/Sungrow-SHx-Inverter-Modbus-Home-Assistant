---
id: T-364
title: Slow start with sub-devices
status: Event
assignee: []
created_date: '2026-12-31T22:52:19Z'
labels:
  - integration
  - person
milestone: m-0
dependencies: []
requires:
  - 'event: josch88 reports the start time on 1.2.0b1 or later (#828)'
priority: high
ordinal: 213000
workflow_history:
  - at: '2026-12-31T22:52:20Z'
    status: Event
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Discussion #828 (josch88): starting took about 5 s, and 31 s on 1.1.0. Cause found by test: silent_units.skipped forgave every unit a device kind may be at once the entry had one of that kind, and T-349 (Dongle unit sweep) widened that to units 2 to 10, so each empty unit behind a dongle was asked twice, with its timeout, at every start. Now only for a device that was not found on the units that answer (silent_units.missed). Done when: josch88 reports the start time on 1.2.0b1 or later.
<!-- SECTION:DESCRIPTION:END -->
