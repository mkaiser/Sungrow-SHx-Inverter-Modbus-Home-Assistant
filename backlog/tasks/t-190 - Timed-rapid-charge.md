---
id: T-190
title: Timed rapid charge
status: Ready
assignee: []
created_date: '2026-12-13T20:11:18Z'
labels:
  - battery
  - agent
milestone: m-4
dependencies: []
ordinal: 72000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Issue #808 (fortem-advisory, SH10RT-20 P023, Pylontech Force H3, direct LAN): the iSolarCloud app offers a one-off rapid charge (25/50/100 % power, up to two hours). Asks whether it is reachable over Modbus and enforced by the inverter, and for an action with power, duration, cancellation and remaining time that returns to self-consumption; use case 1000 W for up to 15 minutes. What exists: the forced charge (13050/13051/13052, doc/scenes.md) needs Home Assistant to end it; the forced-charging window (33208-33214) is enforced by the inverter on SH-RT but refused on every SH-T and SH-RS tried (.wiki/wiki/entities/register-33209.md); the External EMS heartbeat (13080, .wiki/wiki/sources/mkaiser-ems-heartbeat-2026-12-08-summary.md). Decide: an action on the forced charge with a timer in Home Assistant, or on a forced-charging window opened around now (inverter-enforced, SH-RT only); and draft the maintainer's answer on #808.
<!-- SECTION:DESCRIPTION:END -->
