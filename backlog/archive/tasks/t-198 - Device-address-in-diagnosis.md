---
id: T-198
title: Device address in diagnosis
status: Done
assignee:
  - '@claude'
created_date: '2026-12-14T12:55:49Z'
updated_date: '2026-12-14T15:04:47Z'
labels:
  - integration
  - agent
milestone: m-0
dependencies: []
ordinal: 80000
requires:
  - "event: the Diagnosis view seen on the dev instance or the next preview"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Show each device's network address (host and port: inverter, wallbox, other devices of the entry) in the default dashboard's Diagnosis view.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Asked for by the maintainer on 2026-12-14. Today the Diagnosis view (`frontend/settings.js`, `run.js`, `tests.js`) shows no address. Add host:port (and unit id) per device: the inverter (entry's CONF_HOST/CONF_PORT), a wallbox (its own host/port, TLS 516 or behind the dongle), and other devices the entry reads. Read them from the config entry through the integration's websocket/state, not by guessing. Site tab (T-176 (Site diagnosis button)): one row per member. Dashboard only: the address must not go into the diagnosis document (hard constraint: no addresses in tracked files), so keep it out of anything a contributor uploads.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-14 13:10 UTC: done in the repo. `diagnosis_settings.addresses()` gives host, port, unit and TLS of the entry's own device, a wallbox/EnergyBridge behind the same dongle, and a wallbox entry managed by this inverter; the settings command (admin only) returns it as `addresses`, and the *About your installation* card shows it under *Where it answers* (`frontend/settings.js`, texts in `shared.js`). Results card still scrubs the host. Doc: `doc/dashboard_diagnosis.md` section 3. Tests: `tests/test_websocket.py`. Not seen in a browser yet: Verify until it is looked at on the dev instance or the next preview. The Site tab has no settings card, so it shows no addresses; each member's own Diagnosis view does.

2026-12-14 15:05 UTC: seen on the dev instance (:8123, simulator entry, headless Chromium): the About your installation card shows 'Where it answers' with 'Inverter: localhost:5020, unit 1' above the questions. The wallbox and EnergyBridge rows have no device on the dev instance to show; `tests/test_websocket.py` covers them. Done.
<!-- SECTION:NOTES:END -->
