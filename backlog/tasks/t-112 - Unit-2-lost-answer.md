---
id: T-112
title: Unit 2 lost answer
status: Hands
assignee: []
created_date: '2026-11-30T15:30:00Z'
labels:
  - battery
  - agent
milestone: m-4
dependencies: []
requires:
  - "hands: a diagnosis recording what a pack at unit 2 answers to 5000 through a WiNet-S"
ordinal: 17000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Stop filing a lost answer at unit 2 as a battery pack.

*Unblocked by*: a diagnosis recording what a pack at unit 2 answers to 5000 through a WiNet-S.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
**A lost answer at unit 2 is filed as a battery pack**

`battery/discovery.py` reads a timeout on the device type read as "no type code, a pack", so a slave inverter
whose answer was lost may be granted `SUNGROW_BATTERY`, which moves write bounds.

The fix counts only a refusal outside `SETTLES_NOTHING` as a pack, once it is known what a pack at unit 2 answers
to 5000 through a WiNet-S. Wanted: that read, through a WiNet-S with a pack (a diagnosis that records it).
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
- 2026-11-28: moved here from `Todo.md`'s entry; nothing started.
<!-- SECTION:NOTES:END -->
