---
id: T-186
title: Load under external EMS
status: Ready
assignee: []
created_date: '2026-12-13T07:23:39Z'
updated_date: '2026-12-13T07:27:38Z'
labels:
  - integration
  - agent
milestone: m-4
dependencies: []
ordinal: 68000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
An SH10RT-20 under an external EMS (13050 = 3, running state 0x4000) has no meter of its own: its meter registers and the load (13008) read 0 (.wiki/wiki/sources/sh10rt-20-b001v000p023-3p-anonymous-anon-81973857567-battery-unknown-module-summary.md). The integration then shows 0 W of house load and no grid flow, where the energy manager (an iHomeManager at the same site, 8157/8159) measures both. Decide what the inverter shows there: unavailable instead of 0 when 13050 = 3 and the meter reads 0 throughout, and/or take grid and load from an iHomeManager entry on the Site (T-057 (Site-wide sensors)).
<!-- SECTION:DESCRIPTION:END -->
