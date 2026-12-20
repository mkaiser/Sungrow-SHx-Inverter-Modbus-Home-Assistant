---
id: T-215
title: Car back at standalone
status: Ready
assignee: []
created_date: '2026-12-20T00:31:29Z'
updated_date: '2026-12-20T00:45:12Z'
field_updated_at:
  labels: '2026-12-20T00:45:12.150Z'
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
