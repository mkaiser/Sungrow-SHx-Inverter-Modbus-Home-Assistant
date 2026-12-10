---
id: T-169
title: Midnight import threshold
status: Ready
assignee: []
created_date: '2026-12-10T07:51:29Z'
labels:
  - capability-test
  - agent
milestone: m-0
dependencies: []
ordinal: 54000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Let a counter that reset at midnight read more than 0.5 kWh at the first poll after it.

Evidence: Mike Grant's SH15T (#786): imported_energy 90.8->0.7 kWh at 00:08 is reported as imported_energy not to zero, and the check as off by something else, for a house that draws up to 12 kW; .wiki/wiki/sources/sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-5-summary.md.

Where: the two now > 0.5 comparisons of _daily_resets in src/sungrow_modbus/capability_test/plausibility.py. Judge the rest against what the house can have moved since midnight, or against the counter's fall.
<!-- SECTION:DESCRIPTION:END -->
