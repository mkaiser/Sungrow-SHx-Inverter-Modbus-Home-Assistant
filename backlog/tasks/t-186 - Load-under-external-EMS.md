---
id: T-186
title: Load under external EMS
status: WIP
assignee:
  - '@claude'
created_date: '2026-12-13T07:23:39Z'
updated_date: '2026-12-13T11:53:36Z'
labels:
  - integration
  - agent
milestone: m-0
dependencies: []
ordinal: 68000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
An SH10RT-20 under an external EMS (13050 = 3, running state 0x4000) has no meter of its own: its meter registers and the load (13008) read 0 (.wiki/wiki/sources/sh10rt-20-b001v000p023-3p-anonymous-anon-81973857567-battery-unknown-module-summary.md). The integration then shows 0 W of house load and no grid flow, where the energy manager (an iHomeManager at the same site, 8157/8159) measures both. Decide what the inverter shows there: unavailable instead of 0 when 13050 = 3 and the meter reads 0 throughout, and/or take grid and load from an iHomeManager entry on the Site (T-057 (Site-wide sensors)).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-13 12:40 CET: moved to Decision: the description asks the maintainer to choose. Options: (1) the inverter's load and grid sensors go unavailable while 13050 = 3 and the meter registers and 13008 read 0 throughout, rather than a false 0 W; (2) take grid and load from an iHomeManager entry on the same Site (T-057 (Site-wide sensors)); (3) both, unavailable on the inverter and the Site's from the iHomeManager; (4) leave the 0. Recommended: (1) now, which needs no second device and is testable on the anonymous SH10RT-20 reading; (2) once a Site has had an iHomeManager checked live.

2026-12-13 12:52 CET: the maintainer chose option 3, both now: on the inverter, load and grid unavailable while 13050 = 3 and the meter and 13008 read 0 throughout; on the Site, grid and load from an iHomeManager entry on the same Site.
<!-- SECTION:NOTES:END -->
