---
id: T-006
title: iHomeManager unmapped fields
status: Done
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-10T21:53:59Z'
labels:
  - ihomemanager
  - agent
milestone: m-4
dependencies: []
ordinal: 29000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Map the iHomeManager fields left out of its entities.

The second unit is read (.wiki/wiki/entities/device-ihomemanager.md); what it decides is in the notes.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
**The iHomeManager fields left out of its entities**

Each is read and kept in the diagnosis and gets no entity until a reading
makes sense of it (wiki: the iHomeManager page).

- **8554, the output type**: reads 0, "single phase", on a three-phase
  site (three phase voltages, three phase powers).
- **8047 (start/stop) and 8048 (charger mode)**: read 0 and 0xA7, codes
  no document lists.
- **8051-8052, the active power limitation and its ratio**: 8051 reads
  0, not a code of the 0xAA/0x55 pair; 8052 reads 0x7FFF, an unset value.
- **Channel 2 (8565-8574), the PROD.CT**: all zeros on a unit with no
  CT there.
- **8029, the feed-in limit in kW**: only in a third-party template, in
  no Sungrow document.
A second unit, ideally single phase, on other firmware or with a
PROD.CT, decides each: a field whose reading then makes sense gets its
entity in `ihomemanager_descriptions.py`.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-10: the second unit (P023, three phase, no PROD.CT) reads 8554 = 0, 8047 = 0, 8051 = 0, 8052 = 0x7FFF, 8029 = 0 and channel 2 power = 0 as the first did, so none of those earns an entity from it. Only 8048 read a documented code there (0xA0, fast charging; 0xA7 on the first). What is left to decide: an entity for 8048 with unknown codes left unknown, or closing this until a unit with a PROD.CT or a limitation that was set.

2026-12-10: closed without a new entity, the maintainer's go. The left-out fields read the same undocumented or empty values on both units; 8048 gave a documented code on one and 0xA7 on the other. A unit with a PROD.CT or a limitation that was set reopens it.
<!-- SECTION:NOTES:END -->
