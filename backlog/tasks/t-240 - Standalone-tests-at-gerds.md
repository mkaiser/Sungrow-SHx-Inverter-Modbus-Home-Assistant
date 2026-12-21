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

The standalone test does steps 2, 4 and 5 by itself: it stops and starts a car that started by itself (21212 at 1), offers currents only after that, writes the current again if the start left it at 0 (KevinD987's report), and switches the phases while charging. Run it with 5 minutes at one offer by hand beside it, for the late effect.

If the wallbox can be controlled, also build the switch that detaches and attaches it. It must stay available while detached, when 33539 reads Off and unit 3 is silent. Before that: is a write with a car charging safe, and does 85 survive a restart of the inverter?

It decides whether standalone controls (start/stop, current, phases) are built, and with them T-004 (Writable wallbox settings).

2026-12-21 18:17 CET: T-239 (Detach wallbox by click) is done. Start/stop for a car that started by itself is built in `src/sungrow_modbus/wallbox/capability_test.py` and tested against the fake wallbox only. The restore then leaves 21212 at 0 while the car charges: the 1 it read would stop it. The visit needs a release that has this: the terminal script and gerd's Home Assistant use the published library.

2026-12-21 18:26 CET: the start/stop change is committed (643af13), the full gate passed; nothing is running, only this note is uncommitted. Not pushed, not released. Offered to the maintainer, not answered yet: end the false exit 5 of the standalone runs (21203 slow to go back to the house's word; 21203 held at 0 once the car is unplugged), in `_restore` and `_restore_one` of `src/sungrow_modbus/wallbox/capability_test.py`.

2026-12-21 19:48 CET: the false exit 5 is fixed: the restore waits up to ten minutes for 21203 to go back, and takes 0 as back once the car is unplugged. Tested against the fake wallbox only. The repair in Home Assistant uses the same restore, so it can take as long. Next: a release before the visit.

2026-12-21 19:56 CET: the restore fix is committed (8b9d101), the full gate passed; nothing is running, only this note is uncommitted. Twelve commits are unpushed: the maintainer was asked for the push and has not answered. Proposed next, without a car: T-238 (Wallbox under iHomeManager), widened to inverters.

2026-12-21 20:30 CET: released in 0.1.86 (PyPI, GitHub release, preview mirror). Next: update gerd's Home Assistant before the visit; the rest waits for a car (T-205 (Car at gerd's)).
<!-- SECTION:NOTES:END -->
