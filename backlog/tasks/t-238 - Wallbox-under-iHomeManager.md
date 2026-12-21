---
id: T-238
title: Wallbox under iHomeManager
status: Ready
assignee: []
created_date: '2026-12-21T16:15:11Z'
labels:
  - wallbox
  - agent
milestone: m-0
dependencies: []
priority: medium
ordinal: 101000
workflow_history:
  - at: '2026-12-21T16:15:12Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Say that a wallbox is probably managed where an iHomeManager entry reports a charger, and warn before its extended test.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-21 CET: asked for by the maintainer, after the question whether omarr1000's wallbox is managed.

Evidence so far (`.wiki/wiki/entities/device-ihomemanager.md`): an iHomeManager with a Sungrow charger reads 8552 = 1 (idle) or 6 (completed) and 8049 = 0xAA; the two sites without one read 8552 = 0 and 8049 = 0x55. 8048 does not tell them apart.

Now: `DiagnosisRunner.wallbox_management_view` (custom_components/sungrow_modbus/diagnosis.py) says *managed* from an inverter's 33539 or unit 3, else from 21203's moves (`src/sungrow_modbus/wallbox/management.py`); an iHomeManager is not asked. The extended test runs on the owner's word alone (`declared_standalone`).

To build:
1. Where a loaded iHomeManager entry reports a charger (8552 other than 0 and blank, or 8049 on), a wallbox entry without an inverter of its own shows *probably managed by the iHomeManager*, never *standalone*.
2. A warning before that wallbox's extended test, and beside the option *No inverter manages this wallbox*. It warns and does not refuse: the iHomeManager has one charger at most, and nothing yet proves it is this one.
3. Proof, read only: the iHomeManager's charger power (8594) against the wallbox's own power while a car charges. A match makes *probably* into *managed*. evcc or another writer must be off for 21203's moves to count.

Open: whether 8552 reads 0 with a registered wallbox that is offline; no diagnosis shows it.

2026-12-21 17:28 CET: filed, no code changed. Next: step 1, in `DiagnosisRunner.wallbox_management_view`.

2026-12-21 18:01 CET: proposed to the maintainer, not answered yet: widen this to inverters. A wallbox entry declared standalone while an inverter entry's 33539 reads a port, and not named as its manager, gets no warning today (an inverter on its LAN cable, as at gerd's, never sees the wallbox). Status *managed*, *detached* or *probably managed*, a Repairs notice when that contradicts the options, the same warning beside the option and before the extended test. No code changed.
<!-- SECTION:NOTES:END -->
