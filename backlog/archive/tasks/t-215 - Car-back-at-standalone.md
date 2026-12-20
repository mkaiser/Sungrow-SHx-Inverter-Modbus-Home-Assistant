---
id: T-215
title: Car back at standalone
status: Done
assignee:
  - '@claude'
created_date: '2026-12-20T00:31:29Z'
updated_date: '2026-12-20T08:33:48Z'
field_updated_at:
  status: '2026-12-20T08:33:48.598Z'
  assignee: '2026-12-20T08:24:14.064Z'
  labels: '2026-12-20T00:45:12.150Z'
  content: '2026-12-20T08:33:47.714Z'
labels:
  - wallbox
  - agent
milestone: m-4
dependencies: []
priority: medium
ordinal: 91000
workflow_history:
  - at: '2026-12-20T00:31:30Z'
    status: Ready
  - at: '2026-12-20T08:24:14Z'
    from: Ready
    status: WIP
  - at: '2026-12-20T08:33:48Z'
    from: WIP
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
After the test of a standalone wallbox, check that the car it found charging charges again.

Found in the code review of 2026-12-20: the test of an inverter-managed wallbox ends with the car (`_charge_is_back` in
`wallbox/managed_test.py`: charging again, still charging a minute later, else exit 5). The standalone one
(`wallbox/capability_test.py`) reads back its registers only. A car that does not resume after the start ends as "could not
tell", exit 3, and its owner learns of it the next morning.

Plan:
1. Move the managed test's check into one place both use; start is written once more if the car does not resume.
2. Only where a car charged at the start and the start/stop register was written; an unplugged car (control pilot) is no
   alarm.
3. Exit 5 with what to do on site, and the repair in Home Assistant says the same.
4. Tests with `FakeWallbox`: a car that resumes late, never, after the second start, and one unplugged meanwhile. Then
   T-204 (Standalone wallbox) confirms it on hardware.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-20 09:33 CET: built. `async_charge_is_back` in wallbox/capability_test.py, used by both wallbox tests; a car not back makes the start/stop row not restored, so exit 5, the kept snapshot and the repair (now an error) follow; --restore and the repair check it too. Tests: a car late, never, after one more start, unplugged, a lost link. Not seen on hardware: T-204 (Standalone wallbox) confirms it.
<!-- SECTION:NOTES:END -->
