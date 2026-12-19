---
id: T-044
title: Restore through WiNet-S
status: Hands
assignee: []
created_date: '2026-11-30T15:30:00Z'
labels:
  - capability-test
  - agent-live
milestone: m-4
dependencies: []
requires:
  - "hands: a dongle-only run at gerd's with the battery above 30 %, and a cable read after it"
priority: high
ordinal: 31000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Confirm the capability test's restore through a WiNet-S on hardware.

*Unblocked by*: a dongle-only run at gerd's with the battery above 30 % and a cable read after it.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
**The capability test's restore through a WiNet-S, on hardware**

Two dongle-only runs reported all 46 settings written back, but the battery was at 2-3 % (SoC checks skipped) and
no cable read followed. At ra1k_0's SH20T the restore of 33209 was refused five times with 0x04, and that model has
no LAN port.

Wanted: a dongle-only run at gerd's with the battery above 30 % and no car charging, then a cable read of every
snapshot register; and ra1k_0 checking the forced-charging schedule's days in iSolarCloud.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
- 2026-11-28: moved here from `Todo.md`'s entry; nothing started.
<!-- SECTION:NOTES:END -->
