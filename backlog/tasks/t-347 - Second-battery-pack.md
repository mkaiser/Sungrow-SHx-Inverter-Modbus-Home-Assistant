---
id: T-347
title: Second battery pack
status: Decision
assignee: []
created_date: '2026-12-30T13:57:02Z'
updated_date: '2026-12-30T14:42:33Z'
field_updated_at:
  status: '2026-12-30T14:42:33.901Z'
  assignee: '2026-12-30T14:42:33.901Z'
  content: '2026-12-30T14:42:33.901Z'
labels:
  - battery
  - agent
milestone: m-1
dependencies:
  - T-349
priority: low
type: feature
ordinal: 198000
workflow_history:
  - at: '2026-12-30T13:57:05Z'
    status: Ready
  - at: '2026-12-30T14:07:22Z'
    from: Ready
    status: WIP
  - at: '2026-12-30T14:42:33Z'
    from: WIP
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Read a second (third, fourth) SBR or SBH stack's own registers as a device of its own, at the units after the first pack's (#839).

The integration reads one pack, at unit 2 through a dongle or 200 over the cable (`route.pack_units`, custom_components/sungrow_modbus/entry_subdevices.py), so a second stack's cell extremes, state of health and totals are unread; the inverter's own view (5639, power, level) already covers both. Where they are: mDNS at bigz2012 (two SBR224) and at #839 (two SBR192, SH25T) puts battery2 at unit 3 through the dongle and 201 over the cable (device-sbr-battery, "A second pack has units of its own"). Unit 3 is also where a wallbox answers, so the pack probe must tell them apart by what answers, not by the number.

Steps: 1. the diagnosis reads the pack units after the first (3 and 201 on, until one is silent) with the same probe, and records which answered; a diagnosis from a two-stack house confirms the map holds there (devices-wanted.md, not a named owner). 2. a pack device per answering unit, names and entity ids for pack 2 decided (no legacy ids exist for it). Each silent unit costs a timeout and, behind a proxy, about 20 s (contention), so a further unit is asked only after the one before it answered.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-30 15:32 CET: step 1 partly done with T-349 (Dongle unit sweep), uncommitted: the sweep finds every pack (Found.packs: 2, 3, ... through a dongle; 200, 201, ... on the cable) and setup logs the others, reading only the first. Not done: the diagnosis does not probe a second pack yet (PACK_PROBES decides the filename's battery word, so a third probe needs care), and step 2, a device per further pack, which needs the maintainer's decision on its unique ids, names and entity ids (pack 2 has no legacy ids).
<!-- SECTION:NOTES:END -->
