---
id: T-072
title: Daily import at night
status: Hands
assignee: []
created_date: '2026-11-30T15:30:00Z'
labels:
  - inverter
  - agent
milestone: m-4
dependencies: []
requires:
  - "hands: a morning diagnosis download from an RS house that ran the integration overnight (#797)"
priority: low
ordinal: 1000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Find out why the daily import (13036) stays at 0 at night on an SH6.0RS.

*Unblocked by*: a morning diagnosis download from an RS house that ran the integration overnight
([#797](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/797)).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
**Daily import (13036) stuck at 0 at night on an SH6.0RS**

[#797](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/797) (its "13035" is the
protocol address): with the battery empty and the house on the grid, the daily import did not count, so the daily
consumption stalled. Its midnight spike is already clamped (`src/sungrow_modbus/hybrid_inverter/derived.py`).

The readings check *daily counters keep up with the totals* names exactly this (a total rising 1 kWh with its
daily counter unmoved), so a morning diagnosis download from an RS that ran the integration overnight answers it,
with no writes and no capability test.

Needs: that download from an RS house, the reporter's or icefest's, on a build with the check. The reporter
(Diegocampy) offered on #797 to test once the fix is out.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
- 2026-11-28: moved here from `Todo.md`'s entry; nothing started.
<!-- SECTION:NOTES:END -->
