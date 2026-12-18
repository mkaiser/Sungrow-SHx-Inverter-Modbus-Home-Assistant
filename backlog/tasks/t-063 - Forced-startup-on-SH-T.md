---
id: T-063
title: Forced startup on SH-T
status: Hands
assignee: []
created_date: '2026-11-30T15:30:00Z'
labels:
  - inverter
  - agent
  - firmware
milestone: m-4
dependencies: []
priority: medium
ordinal: 5000
requires:
  - "hands: a watched run after dark, in low-SoC standby, at an SH-T on P071, P067 or P041"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Confirm forced startup (13017) on an SH-T firmware beyond P038 ([register 13017](../../.wiki/wiki/entities/register-13017.md)).

*Unblocked by*: a watched run after dark in low-SoC standby at an SH-T on P071, P067 or P041 (devices-wanted, row 11).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
**Forced startup (13017), and the site import limit (32998) as shipped**

What is still to run on hardware. Both are measured and shipped as
controls -- the number *Grid import limit* (W, 10 W step) and the switch
*Low-SoC standby* (off is 13017 on) -- on the firmware the wiki lists
([register 32998](../../.wiki/wiki/entities/register-32998.md),
[register 13017](../../.wiki/wiki/entities/register-13017.md), which carry
what every run measured).

| Case | What it settles | How, where |
| --- | --- | --- |
| 13017 left on, on other firmware | whether the inverter flips `0xAA` back by itself (#444). Held 90 min on P020 (wiki: register-13017); not watched elsewhere | a watched run after dark, reading the register back, at any house that has the switch |

13017 as a switch is settled on P020, P022 and P023 (wiki: register-13017); the SH-T is T-063 (Forced startup on SH-T).

Not worth a run: a full battery at night, a forced charge into a full
battery (the engine skips at 90 %), a forced discharge.

**A watch that drives Home Assistant presses through
`scripts/dev/ha_watch.py`** rather than a `finally` block of its own: it mints
its credential when it restores, which is what the watch of 2026-11-17 could
not do, waits for a run in flight instead of interrupting one, and exits 5
where the house is left changed. Its first real use is the next 13017 watch.

**The engine refuses an inverter in low-SoC Standby** ("reports
'Standby'"), though a forced charge wakes one by itself in ~2 min (EMS or
schedule, bar12). Whether the import-limit check should command that
charge and wait for the start instead of refusing: decide with the
diagnosis's rework.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
- **2026-11-22**, gerd's night window (T-063 (Forced startup on SH-T)'s P022 half, T-032): 13017 did as told on P022 and
  P022 joined `CONFIRMED_ON_FIRMWARE`; a watched restart showed one start is enough (the night
  boot waits ~4.5 min in Standby), so `async_ensure_running` no longer re-sends into Standby.
  Two diagnosis bugs found and fixed on the way: the forced startup dry run waited out its
  10-minute deadline, and `--restart-only` was refused at night. Wiki:
  `sources/gerd-forced-startup-and-restart-2026-11-22-summary.md`.
<!-- SECTION:NOTES:END -->
