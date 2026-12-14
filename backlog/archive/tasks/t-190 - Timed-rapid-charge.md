---
id: T-190
title: Timed rapid charge
status: Done
assignee:
  - '@claude'
created_date: '2026-12-13T20:11:18Z'
updated_date: '2026-12-14T21:53:24Z'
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

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-14 CET: measured on the maintainer's SH10RT (P020), 13:56-14:00: 1000 W, 0xAA, External EMS and a 900 s heartbeat charged at 1000 W, and at 0 the inverter returned to self-consumption and cleared the command and power itself (wiki raw mkaiser-ems-charge-2026-12-14). Built: actions charge_battery (power, duration 10-1000 s; only from self-consumption; TIMED_CHARGE_CONTROL granted on P020) and end_battery_charge (heartbeat 1, only for a charge this Home Assistant started; an energy manager's External EMS is refused). Docs: integration_help Actions. Verify: a user on a released version, and another firmware's watched charge to widen the grant.

2026-12-14 CET: withdrawn by the maintainer: the integration carries Modbus features only, not actions built on top of them. The actions charge_battery/end_battery_charge and TIMED_CHARGE_CONTROL (e99c4f1, pushed) are reverted; the measurement stays in the wiki (register 13080, source mkaiser-ems-charge-2026-12-14); the rule is in doc/architecture.md, Goals. #808 gets an answer pointing to an automation over the existing entities.

2026-12-14 CET, session close: the app's rapid charge read over Modbus on the maintainer's SH10RT (wiki source mkaiser-rapid-charge-2026-12-14, 9272041): VPP (13050 = 4) with 0xAA at the asked power, under the heartbeat 13080, topped up to 600 by the cloud every five minutes and left to run out at the end. Nothing to build: the decision (Modbus features only, no number entity for 13080) is in doc/architecture.md, Goals; the how-to is doc/integration_help.md, Charging the battery for a while. Left for the maintainer: post the #808 draft (tmp/replies.md) once the help page is pushed.
<!-- SECTION:NOTES:END -->
