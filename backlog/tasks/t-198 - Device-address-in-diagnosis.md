---
id: T-198
title: Device address in diagnosis
status: Ready
assignee: []
created_date: '2026-12-14T12:55:49Z'
updated_date: '2026-12-14T12:55:58Z'
labels:
  - integration
  - agent
milestone: m-0
dependencies: []
ordinal: 80000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Show each device's network address (host and port: inverter, wallbox, other devices of the entry) in the default dashboard's Diagnosis view.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Asked for by the maintainer on 2026-12-14. Today the Diagnosis view (`frontend/settings.js`, `run.js`, `tests.js`) shows no address. Add host:port (and unit id) per device: the inverter (entry's CONF_HOST/CONF_PORT), a wallbox (its own host/port, TLS 516 or behind the dongle), and other devices the entry reads. Read them from the config entry through the integration's websocket/state, not by guessing. Site tab (T-176 (Site diagnosis button)): one row per member. Dashboard only: the address must not go into the diagnosis document (hard constraint: no addresses in tracked files), so keep it out of anything a contributor uploads.
<!-- SECTION:PLAN:END -->
