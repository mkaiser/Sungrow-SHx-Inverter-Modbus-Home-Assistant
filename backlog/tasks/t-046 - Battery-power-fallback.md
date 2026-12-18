---
id: T-046
title: Battery power fallback
status: Hands
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-18T22:16:59Z'
labels:
  - inverter
  - agent
milestone: m-4
dependencies: []
priority: low
ordinal: 14000
requires:
  - "hands: a diagnosis from a house whose inverter refuses 5214"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide *Battery power*'s fallback where 5214 is refused.

*Unblocked by*: a diagnosis from a house whose inverter refuses 5214.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
**Battery power where 5214 is refused (#655, #770)**

The fallback to 13022 is built on ten firmwares' evidence but has never met a house that refuses 5214. Once one
is seen: decide whether the *Battery power* entity falls back too, and check *Inverter self consumption
(estimated)* on that path (its other questions are settled: a 15-minute mean, an energy sensor, and the number
kept in Standby). Evidence: `.wiki/wiki/queries/is-battery-power-firmware-dependent.md`.

Decided (maintainer, 2026-11-11): not to be asked for on #655.

Wanted: a diagnosis of an SH8.0RS on #655's firmware, or of SAPPHIRE 51.0x. A third-party battery is not enough:
the maintainer's is one and its 5214 answers, so what is wanted is a house where the register is refused.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
- 2026-11-28: moved here from `Todo.md`'s entry; nothing started.
<!-- SECTION:NOTES:END -->
