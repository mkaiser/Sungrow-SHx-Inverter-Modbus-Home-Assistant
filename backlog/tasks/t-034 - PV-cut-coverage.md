---
id: T-034
title: PV cut coverage
status: Hands
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-18T22:17:02Z'
labels:
  - inverter
  - agent
  - firmware
milestone: m-4
dependencies: []
priority: medium
ordinal: 12000
requires:
  - "hands: a capability test on one of the listed firmwares"
  - "hands: one evening's watch on a confirmed device"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Extend the PV cut (31211) beyond its confirmed firmwares ([register 31211](../../.wiki/wiki/entities/register-31211.md)), and learn whether a cut survives a night.

Confirmed since this task was written: P069 (SH-T) and P070 (SH-RS), in `capabilities.CONFIRMED_ON_FIRMWARE`. Still without a watched write: P057, P059, P068, P073 (SH-RS) and P041 (SH-T).

*Unblocked by*: a capability test on one of those five; one evening's watch on a confirmed device.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
**The PV cut (31211, #738) beyond the confirmed firmwares**

Two questions: which further firmware takes the cut, and whether a cut survives a night or a restart, or
iSolarCloud rewrites it. No firmware here or at the maintainer's P020 extends the list; the survival half needs
only a confirmed device. What is confirmed: `.wiki/wiki/entities/register-31211.md`.

Wanted: a capability test on `SUNSTONE-H_B000.V001.P068`, `B000.V002.P067`, `B000.V002.P059`, `B000.V002.P057` or
`PEARL-H_B001.V001.P038`; and one evening's watch on a confirmed device. gerd's P022 is one, but the overnight leg
leaves 31211 set, which costs him a morning's generation if the restore fails, so ask for that leg explicitly and
measure the restart first.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
- 2026-11-28: moved here from `Todo.md`'s entry; nothing started.
<!-- SECTION:NOTES:END -->
