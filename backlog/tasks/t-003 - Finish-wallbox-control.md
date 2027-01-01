---
id: T-003
title: Finish wallbox control
status: Dependency
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2027-01-01T21:32:19Z'
field_updated_at:
  content: '2027-01-01T21:32:19.906Z'
labels:
  - wallbox
  - agent-live
milestone: m-4
dependencies:
  - T-204
  - T-205
priority: medium
ordinal: 19000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Finish controlling the wallbox: the mode select's timing and the managed test from Home Assistant, and the controls of a standalone wallbox.

*Unblocked by*: a car at gerd's and a standalone wallbox; the maintainer's decision on the standalone controls follows the latter.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
The plan is shared: [Wallbox plan](../docs/doc-001%20-%20Wallbox-plan.md), sections 10 and 11.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-13 15:56 CET: the maintainer chose option 3 for the user-defined window: two time entities, Wallbox window start and end (time.py, EvChargerWindowTime), written as the one four-word write watched on 2026-11-20, only in mode 163, only what the app's dial sets (10-minute steps, an hour or more, 00:00 as the end for midnight); the mode select leaves the window alone. Behind EV_CHARGER_WINDOW_CONTROL, granted on no firmware yet. Next, no car needed: over the VPN at gerd's, set user-defined mode, write a window from Home Assistant's entity and read it back, put the app's window back, record it in a raw note named *wallbox-window*, then add P022 to CONFIRMED_ON_FIRMWARE. Also: doc/evcc.md now tells evcc users to set a whole day's window. gerd's site has no car charges for now (VPN only); the rest of this task (mode select timing on a dark night, the managed test from HA, a standalone wallbox) waits on a car or other hardware.

2026-12-13 17:48 CET: the window's read-back done at gerd's over VPN, no car (raw: gerd-wallbox-window-2026-12-13): ev_charger.window_words as one four-word write in mode 163 read back word for word on P022, so EV_CHARGER_WINDOW_CONTROL is granted there and the Wallbox window entities go live on it with the next release. Found: in 163 the inverter moves a window whose end has passed on within seconds; the four words are one window whatever the mode. Everything put back word for word; tunnel down. Left: a car at gerd's for the mode select's timing and the managed test from Home Assistant, and a standalone wallbox.

2026-12-13 21:39 CET: released in 0.1.73 (PyPI, GitHub release, preview mirror).

2026-12-29 09:50 CET: josch88 (discussion #828) misses the wallbox controls behind an inverter on P023: EV_CHARGER_CONTROL is confirmed on P022 only. A run of the managed wallbox test with a car charging there would unlock them; the reply is drafted in tmp/replies.md.

2027-01-01 22:32 CET: the controls are confirmed on P023 too, by Josch's managed test (#828, T-345 (Managed test via dongle)); PV surplus, scheduled, grid purchase and the window were not written there, so EV_CHARGER_WINDOW_CONTROL stays on P022.
<!-- SECTION:NOTES:END -->
