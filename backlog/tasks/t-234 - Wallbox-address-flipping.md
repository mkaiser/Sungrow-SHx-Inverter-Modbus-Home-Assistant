---
id: T-234
title: Wallbox address flipping
status: Ready
assignee: []
created_date: '2026-12-21T11:12:28Z'
updated_date: '2026-12-21T11:19:43Z'
field_updated_at:
  labels: '2026-12-21T11:17:09.610Z'
  content: '2026-12-21T11:19:43.189Z'
labels:
  - wallbox
  - agent
milestone: m-0
dependencies: []
priority: high
ordinal: 97000
workflow_history:
  - at: '2026-12-21T11:12:29Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
A wallbox on LAN and WLAN announces two addresses for one serial. Where its owner did not type the address, async_step_zeroconf (config_flow.py) moves the entry to whichever was announced last and reloads it, even while it works.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-21 CET: found in Omar's second AC22E-01 reading (.wiki/wiki/sources/ac22e01-omar-anon-81163592049-wallbox-tls-2-summary.md): two mDNS records, info ending ;1; and ;2;; readable in 55 % of the minutes, the inverter 99.8 %. Reproduced with a loaded entry: LAN, WLAN, LAN announced gives three moves and three reloads. Proposed: follow an announcement only while the entry does not work (not LOADED, or its last poll failed), so a wallbox with a new address is still followed; test both in tests/test_wallbox_by_address.py. Workaround for owners: Reconfigure and type the address.

2026-12-21 12:19 CET: no code changed yet; the maintainer has been asked whether to build the fix before the push, no answer so far.
<!-- SECTION:NOTES:END -->
