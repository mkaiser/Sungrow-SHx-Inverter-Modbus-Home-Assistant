---
id: T-240
title: Standalone tests at gerd's
status: Dependency
assignee: []
created_date: '2026-12-21T16:48:19Z'
labels:
  - wallbox
  - agent-live
milestone: m-4
dependencies:
  - T-205
priority: medium
ordinal: 103000
workflow_history:
  - at: '2026-12-21T16:48:38Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Test gerd's wallbox detached from the inverter, with a car charging: start/stop, current and phases at its own registers.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-21 CET: asked for by the maintainer. No car at gerd's for about two months, and the maintainer is not on site, so this waits for T-205 (Car at gerd's). T-204 (Standalone wallbox) is the same question at another owner's wallbox; either one answers it for T-003 (Finish wallbox control).

Known from 2026-11-29 (`.wiki/wiki/queries/what-does-a-wallbox-do-without-its-inverter.md`): five runs over TLS offered 6-16 A and the car stayed at about 16 A; start/stop was skipped every time (21212 reads 1 while charging); 21204 did nothing while idle; 21203 was not put back in time (exit 5). A colleague's AC22E-01 is reported to switch phases under evcc; its firmware and connection are unknown.

Steps, somebody beside the car:
1. Detach: 33539 = 85 over the cable, as in T-239 (Detach wallbox by click); 161 attaches it again. Save the settings first.
2. The order evcc uses: enable (21211 = 1), start (21212 = 0), then the current (21203). Offer 6, 8 and 10 A, well below the car's 16 A, and wait at least 5 minutes at one of them: a late effect was suspected.
3. The same with Plug&Play (21298) off and on: does a charge that started by itself ignore 21203? A guess, not measured.
4. Stop and start with 21212, timed, whatever it reads while charging.
5. Phases while charging: stop, 21204, start; 21270 and the phase currents tell.
6. 75 s of silence: does it fall back to the offline current (21299)?
7. Put everything back, attach again, check that the inverter manages it.

Before the visit, no car needed: the capability test skips start/stop when 21212 reads 1 while charging, and steps 2 to 4 need it to go on; decide there whether the test learns this or a field script does it.

If the wallbox can be controlled, also build the switch that detaches and attaches it. It must stay available while detached, when 33539 reads Off and unit 3 is silent. Before that: is a write with a car charging safe, and does 85 survive a restart of the inverter?

It decides whether standalone controls (start/stop, current, phases) are built, and with them T-004 (Writable wallbox settings).

2026-12-21 18:01 CET: T-239 (Detach wallbox by click) is done and archived: 33539 takes 85 and 161 over Modbus. Running: the full gate (`make test`, log /tmp/t.log; quick and backlog-check in /tmp/q.log and /tmp/b.log). Uncommitted until it passes: the raw note and wiki pages of `gerd-wallbox-detach-2026-12-21`, the comment in `src/sungrow_modbus/hybrid_inverter/ev_charger.py`, the archived T-239 (Detach wallbox by click), this file. Next: commit them with `.agents/tools/commit.py`; then, offered to the maintainer and not answered yet, start/stop in the standalone test while a car charges (`_start_stop` in `src/sungrow_modbus/wallbox/capability_test.py`).
<!-- SECTION:NOTES:END -->
