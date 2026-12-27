---
id: T-057
title: Site-wide sensors
status: Verify
assignee:
  - '@claude'
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-13T08:04:22Z'
labels:
  - integration
  - agent
milestone: m-4
priority: medium
ordinal: 2000
dependencies:
  - T-206
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Verify the Site's sensors (several inverters added up) on a real cluster.

Built and released: the Site entry and its sensors (`site_descriptions.py`, `doc/architecture.md`). Left: a cluster in daylight, T-206 (Cluster in daylight), showing the sums against the members; the totals' behaviour when the member set changes is T-301 (Site totals membership step).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
**Site-wide sensors for several inverters**

Each inverter is its own config entry, so nothing adds them up, and the
answer today is documented helpers: `doc/energy_dashboard.md` (*Several
inverters*) says what to sum, what to take from the master only and what
never to sum.

Open: entities of the integration's own, **only if users ask**. They need
something above the one-entry-per-inverter rule (`doc/architecture.md`): the
entry that is the cluster's master owns a "Site" device, found by the roles
the diagnosis already measures (*measured* or *inferred*), and the sensors
are unavailable, not 0, when a member is. `total_site_pv_power` already
exists for the inverter that has a second one on its supply, so the Site
wording has a precedent.

Names, in the existing convention (sentence case, the device name added by
Home Assistant, the ids in English). **Agreed by the maintainer
2026-11-12**; they go into `scripts/generate/tables/naming.py` when the
entities are built:

| Entity | Name | Id (device "Site") |
| --- | --- | --- |
| Summed PV power | Site PV power | `sensor.site_pv_power` |
| Summed AC output | Site AC output power | `sensor.site_ac_output_power` |
| Summed daily PV energy | Site daily PV generation | `sensor.site_daily_pv_generation` |
| Summed total PV energy | Site total PV generation | `sensor.site_total_pv_generation` |
| Summed battery charge / discharge power | Site battery power | `sensor.site_battery_power` |
| The meter's own values, taken from the master | Grid power, as on the master | no new entity |
| Inverters in the sum | Site inverters counted | `sensor.site_inverters_counted` (diagnostic) |

The device: "Sungrow site" (or the system name the owner gives in setup),
with each inverter keeping its own "SH10RT" or name. German: "Anlage" for
site ("Anlage PV-Leistung", "Anlage Tagesertrag PV"). A user who wants other
words renames the helper, not the integration.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-09: the maintainer asked for it at fwitten's two-inverter house. Built: the master/slave question in setup and options (cluster.py), the Site device and ten sensors (site.py, site_descriptions.py), the energy guide corrected (a master's load and consumption leave the slaves out), tests/test_site.py. Next: the dashboard's one Home per cluster, once the maintainer picked a layout; live check at a cluster in daylight: Site load power against the house.
2026-12-10: the maintainer picked the layout (one set of tabs per cluster, parts headed Master / Slave). Setup's question names each inverter with its address and serial, since two of one model read alike; a second inverter typed in by address is now asked for a name. doc/master_slave.md is the guide, with screenshots. Checked on two simulated inverters: a master reading -600 W beside a slave's 2450 W gives Site load power 1850 W.
2026-12-10: the dashboard is built: a master and its slaves share one set of tabs (Home and Energy from the Site sensors, a part per inverter elsewhere), inverters that stand alone have their name on the tab, and an unanswered pair is pointed to the question. The strategy is tested in Node.js (tests/test_dashboard_strategy.py); checked in a browser on two simulated inverters. Left: the live check at a cluster in daylight, after a release.
2026-12-10: the maintainer asked for the Site beside the master, not under it. It is a config entry of its own now (KIND_SITE): its Configure holds the answer, deleting it ends the cluster, a removed inverter leaves it standing with a repair naming who is missing. Its ids carry its entry id, so another master keeps the sensors. Its sensors follow the members' entries, whatever order they load in. The full gate passed.
2026-12-10: the oddities of the fwitten walkthrough are fixed: the search field says what to type and stays honest after a miss, the pick list groups the addresses of one inverter, a slave is not offered its master's ids, nothing is preselected beside a second inverter whose old ids are unproven, the last page names the inverter still waiting, the running state is translated on device-scoped ids (value `running`, was `Running`: name it in the release notes). Checked in a browser in German with two simulated inverters. Left: the live check at a cluster in daylight, after a release.
2026-12-10: three and four inverters are tested. The maintainer asked for the setting for another make's inverter on the Site: it is there now, as a list of the inverters that are neither master nor slave (another make, an SG, a hybrid that works alone), each with a name, its power, today's and the lifetime kWh, and whether it has a meter of its own. Home draws the wiring from it (frontend/site.js), checked in a browser with a slave that stopped answering. What the master's options said of it moves to the Site, and back when the Site is deleted.
2026-12-10: the maintainer asked for a hierarchy in the dashboard and one flow with every inverter: several devices now have two rows of tabs (Site, each inverter, a wallbox entry; below, each one's views), and Home of the Site draws PV and battery of each inverter, the other makes', the grid and the house in one picture, for the power and the day (`frontend/tabs.js`, `site.js`). Checked in a browser on simulators: links between tabs, going back, a phone's width, a copy taken over and edited, a silent slave. Setup recommends and preselects starting fresh, with the YAML package's ids second.
2026-12-10: the maintainer dropped the question whether another inverter has a grid meter of its own, on the Site and on an inverter's own page: only one behind the same meter is added. Entry minor version 4 lets go of what was entered as separately metered, with a warning in the log. For the release notes: a house that used it loses Total site PV power, until an inverter behind the meter is named.

2026-12-13 CET: built and released (0.1.72); nothing left for an agent. Verify: at a master-and-slave cluster in daylight, Site load power against the house's load, and the Site's Home with a member that stops answering (unavailable, not 0). The on-demand need is spent: the maintainer asked for it at fwitten's.
<!-- SECTION:NOTES:END -->
