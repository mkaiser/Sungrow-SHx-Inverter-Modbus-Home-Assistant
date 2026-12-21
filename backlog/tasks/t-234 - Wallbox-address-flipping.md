---
id: T-234
title: Wallbox address flipping
status: Verify
assignee: []
created_date: '2026-12-21T11:12:28Z'
updated_date: '2026-12-21T14:14:25Z'
field_updated_at:
  status: '2026-12-21T12:00:11.095Z'
  labels: '2026-12-21T11:17:09.610Z'
  content: '2026-12-21T14:14:25.777Z'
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
  - at: '2026-12-21T12:00:11Z'
    from: Ready
    status: Verify
requires:
  - "event: Omar's wallbox entry, its address not typed, stays available on the release that carries this"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
A wallbox on LAN and WLAN announces two addresses for one serial. Where its owner did not type the address, async_step_zeroconf (config_flow.py) moves the entry to whichever was announced last and reloads it, even while it works.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-21 CET: found in Omar's second AC22E-01 reading (.wiki/wiki/sources/ac22e01-omar-anon-81163592049-wallbox-tls-2-summary.md): two mDNS records, info ending ;1; and ;2;; readable in 55 % of the minutes, the inverter 99.8 %. Reproduced with a loaded entry: LAN, WLAN, LAN announced gives three moves and three reloads. Proposed: follow an announcement only while the entry does not work (not LOADED, or its last poll failed), so a wallbox with a new address is still followed; test both in tests/test_wallbox_by_address.py. Workaround for owners: Reconfigure and type the address.

2026-12-21 12:19 CET: no code changed yet; the maintainer has been asked whether to build the fix before the push, no answer so far.

2026-12-21 13:00 CET: built, the maintainer's go. wallbox_address.py remembers an announced address; the entry moves there after UNSETTLED_POLLS silent polls or a failed setup, and back the same way; a typed address never moves. Tests: tests/test_wallbox_two_addresses.py. Seen on mocks only. Verify: Omar's wallbox on the release that carries it, without a typed address, stays available. Not pushed, not released.

2026-12-21 13:44 CET: committed (90becbe), pushed, in 0.1.84. Omar's screenshot shows the entry unloaded for stretches of up to 42 minutes. The reply asks whether the wallbox stays available.

2026-12-21 15:14 CET (close): the question to Omar is posted on #786; no answer yet.

2026-12-21 15:35 CET: Omar on #786 (14:18 UTC): on 0.1.85 it looks like it is working, but only for a short time so far. Stays in Verify until it held for some days.
<!-- SECTION:NOTES:END -->
