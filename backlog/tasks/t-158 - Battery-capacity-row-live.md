---
id: T-158
title: Battery capacity row live
status: Ready
assignee: []
created_date: '2026-12-04T22:35:41Z'
labels:
  - integration
  - agent-live
milestone: m-0
dependencies: []
ordinal: 44000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Check the Energy view's battery capacity row on Home Assistant 2026.12, and that Add these for me leaves the capacity empty.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
The Energy view lists *Battery capacity high precision* as **Home battery storage → Battery capacity** (`frontend/layout.json` role `capacity`, `frontend/energy-setup.js`); Home Assistant 2026.12 takes a sensor there (`entity_capacity`). **Add these for me** deliberately leaves it out: 5639 is the pack's reported size, not necessarily the usable capacity the field asks for (maintainer's call, 2026-12-04).

On a Home Assistant 2026.12 with an empty Energy dashboard (the dev instance, simulator):
1. The Energy view shows the capacity row with the sensor's name, id and reading.
2. Press Add these for me: the battery source is saved without `capacity` or `entity_capacity`, and `energy/validate` reports nothing beyond missing statistics.
3. Pick the sensor by hand in the Energy dashboard's battery dialog: it is offered (device class energy_storage, kWh) and accepted.
4. On a house whose inverter reports no capacity (5639 = 0, sensor unavailable), the row shows it unavailable and nothing breaks.

Findings go into `doc/energy_dashboard.md` where they change what an owner does.
<!-- SECTION:PLAN:END -->
