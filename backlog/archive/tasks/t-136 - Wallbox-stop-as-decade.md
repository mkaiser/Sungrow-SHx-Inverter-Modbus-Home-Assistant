---
id: T-136
title: Wallbox stop as decade
status: Done
assignee: []
created_date: '2026-12-01T06:11:00Z'
updated_date: '2026-12-01T10:31:00Z'
labels:
  - wallbox
  - agent
milestone: m-0
dependencies: []
ordinal: 42000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide when a car that stops during the wallbox's current steps may be read as a decade error.

Found by T-127 (Code review round), unit Other devices. In src/sungrow_modbus/wallbox/capability_test.py, `_current_steps` records DECADE (code 4, 'the setting is read a decade too low') if any step's car stopped, and DECADE in the results beats CONFIRMED; `_follow` gives DECADE if any row stopped, even after rows the car followed. A run that confirmed 6 A (the car drew 6 A, which already proves 0.1 A per count) and then saw the car finish or suspend at 8 A (status 6 or 5) publishes a decade finding, which the wallbox ledger ranks FINDING and marks every later pass as contradicted by.

Options:
1. DECADE only when no earlier step of the same run was followed or confirmed; otherwise INCONCLUSIVE ('the car stopped at X A'). A sound reading of the evidence, no hardware needed.
2. Option 1, and also require the stop with status 2 or 4 (not 5 'suspended by the vehicle' or 6 'completed'), so a car that ends its own session never reads as the wallbox's decade.
3. Leave as is.

The wallbox ledger has no per-check revisions, so a changed rule does not re-ask kept runs; say whether kept DECADE rows should be cleared.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-01: decided by the maintainer: DECADE only if no earlier step of the same run was followed or confirmed, and the car stopped while the wallbox reports standby (2) or suspended by the charge point (4); any other status (1 unplugged, 5 suspended by the vehicle, 6 completed, ...) gives INCONCLUSIVE 'the car stopped at X A (status)'. Gerd's run 4 (wiki: gerd-wallbox-uncoupling-2026-11-29) would have been inconclusive. No kept DECADE rows to clear: that ledger was cleared.

Done: capability_test._stop_verdict gives DECADE only when no earlier current step confirmed and no follow step was followed in the run, and the stop's status is 2 or 4 (DECADE_STOP_STATUSES); otherwise INCONCLUSIVE 'the car stopped at X A (status <name>)', code 3. A stop also ends the current steps. FakeWallbox's under-minimum stop now reads status 4 (stop_status, was 5) so the existing decade tests keep their meaning; car_stops_at_a/car_stop_status model a car ending its own session. Tests: stop at 8 A after 6 A confirmed (status 6), first-step stop with status 5, first-step stop with status 2, and the follow likewise (after a followed step; first stop with 2, 4, 5, 1). Wiki: device-wallbox.
<!-- SECTION:NOTES:END -->
