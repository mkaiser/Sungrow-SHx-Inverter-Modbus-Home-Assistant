---
id: T-158
title: Battery capacity row live
status: Done
assignee:
  - '@claude-t158'
created_date: '2026-12-04T22:35:41Z'
updated_date: '2026-12-06T01:53:22Z'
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

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-06 02:50 CET. Dev instance (HA 2026.12.0, simulator), `energy:` added to config/configuration.yaml for the test (not committed). Step 1 pass: Energy view lists Home battery storage -> Battery capacity, name, id, 0.01 kWh (Playwright, scratchpad). Step 2 pass: Add these for me saved the battery source without capacity/entity_capacity; energy/validate empty. Step 3 pass: battery dialog, Use a sensor: offered (picker filters by unit Wh/kWh/MWh only, so every kWh sensor is listed, daily counters included); saved as entity_capacity, validate empty. Step 4 running: simulator on a seed with 5638=[0] (scratchpad seed0.json); slowest tier polls every 600 s. Next: check unavailable row, /energy renders, then restore (energy store, sim seed, configuration.yaml).

2026-12-06 02:58 CET. Step 4 pass: with 5639=0 the sensor reads unknown (not unavailable); the Energy view row shows Unknown, /energy renders with entity_capacity on it, no page or console errors, energy/validate empty. The 2026.12 frontend derives the capacity as Number(state)*unit factor and keeps it only if finite and > 0 (hass_frontend 7904), so unknown means no capacity, not 0. doc/energy_dashboard.md: Use a sensor, pick by name (the list holds every kWh sensor), Unknown, dismiss the Daily counters in 2026.12's not-yet-added meters list. Dev instance restored: energy store removed, configuration.yaml reverted, stock seed, HA and simulator stopped as found. Done.
<!-- SECTION:NOTES:END -->
