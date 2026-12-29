---
id: T-186
title: Load under external EMS
status: Verify
assignee:
  - '@claude'
created_date: '2026-12-13T07:23:39Z'
updated_date: '2026-12-21T11:12:55Z'
field_updated_at:
  content: '2026-12-21T11:12:55.253Z'
labels:
  - integration
  - agent
milestone: m-4
dependencies: []
priority: medium
ordinal: 68000
requires:
  - "hands: an iHomeManager house on a released version: the inverter's grid and load unavailable, the flow's grid and house the iHomeManager's, and the Energy view suggesting its counters"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
See, at an iHomeManager house, that an inverter under an external EMS shows no false 0 W load or grid flow, and that the manager's readings take their place.

An SH10RT-20 under an external EMS (13050 = 3, running state 0x4000) has no meter of its own: its meter registers and the load (13008) read 0 (.wiki/wiki/sources/sh10rt-20-b001v000p023-3p-anonymous-anon-819738-battery-unknown-module-summary.md). The integration then shows 0 W of house load and no grid flow, where the energy manager (an iHomeManager at the same site, 8157/8159) measures both. Decide what the inverter shows there: unavailable instead of 0 when 13050 = 3 and the meter reads 0 throughout, and/or take grid and load from an iHomeManager entry on the Site (T-057 (Site-wide sensors)).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-13 12:40 CET: moved to Decision: the description asks the maintainer to choose. Options: (1) the inverter's load and grid sensors go unavailable while 13050 = 3 and the meter registers and 13008 read 0 throughout, rather than a false 0 W; (2) take grid and load from an iHomeManager entry on the same Site (T-057 (Site-wide sensors)); (3) both, unavailable on the inverter and the Site's from the iHomeManager; (4) leave the 0. Recommended: (1) now, which needs no second device and is testable on the anonymous SH10RT-20 reading; (2) once a Site has had an iHomeManager checked live.

2026-12-13 12:52 CET: the maintainer chose option 3, both now: on the inverter, load and grid unavailable while 13050 = 3 and the meter and 13008 read 0 throughout; on the Site, grid and load from an iHomeManager entry on the same Site.

2026-12-13 18:30 CET: part 1 built: Derived.grid_unmeasured (13050 = 3 and the load, meter and export all 0) takes the load, the meter and its phases, import/export power, the daily import and export and the inverter's self-consumption to unavailable (UNMEASURED_UNDER_EMS); those entities also listen to the tiers the verdict reads. tests/test_external_ems_grid.py; doc/integration_help.md; the anonymous SH10RT-20 summary. Part 2 open: a Site exists only for a master/slave cluster, so the single SH10RT-20 under an iHomeManager that raised this has no Site to take grid and load from; asked the maintainer where they should appear.

2026-12-13 19:49 CET: the maintainer chose: the iHomeManager keeps its own device, gets a dashboard tab (view 'manager'), and its grid and house stand in for an inverter's in the flows where those read unavailable (standIn in shared.js; flow.js, site.js; layout revision 13, module 7). The consumption and load/grid flags computed from the zeros are unavailable too. Tests: test_dashboard_strategy.py (strategy and standIn in Node), test_external_ems_grid.py. Left: a look in a real browser with an iHomeManager entry, which needs one (kev-wegn's or Daniel J's) or the simulator's; the Energy view's suggestions still name the inverter's meter.

2026-12-13 21:39 CET: released in 0.1.73 (PyPI, GitHub release, preview mirror).

Next: a look at the dashboard in a real browser with an iHomeManager entry (kev-wegn's or Daniel J's, or the simulator's); the Energy view's suggestions still name the inverter's meter.

2026-12-13 CET: the rest built and looked at in a browser on the simulator (an SH10RT under External EMS and an iHomeManager entry): the flow's house is now the iHomeManager's Load power (override_state), not a balance of the one inverter's PV; the Energy view suggests its import/export counters and grid power while the inverter's grid reads unavailable (managedGrid in energy-setup.js; layout revision 14, module 8); the iHomeManager's results card no longer fails (DocumentedRuns.tests). Left as is: the Since installation tiles keep the inverter's held-still grid totals; the iHomeManager's are on its tab. Verify: a real iHomeManager house.

2026-12-13 23:04 CET: released in 0.1.74 (PyPI, GitHub release, preview mirror). Verify: an iHomeManager house on 0.1.74, kev-wegn's the obvious one.

2026-12-21 CET: an anonymous SH20T on P073 under an iHomeManager, on 0.1.75 (#786): 13050 = 3 and the load, meter and export all 0, so Derived.grid_unmeasured holds there; a download carries no entity states, so the look itself is still open.

2026-12-21 CET: Omar's SH10T under an iHomeManager: total_consumed_energy is unavailable as built, and the owner reads that as a fault. The reply explains it.
<!-- SECTION:NOTES:END -->
