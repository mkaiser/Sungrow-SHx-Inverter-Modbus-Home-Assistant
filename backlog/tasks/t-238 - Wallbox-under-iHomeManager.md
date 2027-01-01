---
id: T-238
title: Wallbox under iHomeManager
status: Verify
assignee: []
created_date: '2026-12-21T16:15:11Z'
updated_date: '2027-01-01T18:54:44Z'
field_updated_at:
  status: '2026-12-21T19:15:53.681Z'
  content: '2027-01-01T18:54:44.913Z'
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
  - at: '2026-12-21T19:15:53Z'
    from: Ready
    status: Verify
requires:
  - "event: a car charges in a house with an iHomeManager and a loaded wallbox entry, and the management attribute names the two powers"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Say that a wallbox is probably managed where an iHomeManager entry reports a charger or an inverter entry has a port for one, and warn where the owner's answer says otherwise.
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

2026-12-21 20:16 CET: steps 1 and 2 built, widened to inverters (`custom_components/sungrow_modbus/wallbox_manager.py`, `tests/test_wallbox_manager.py`): *probably managed* and *detached* in the `management` attribute, a repair where the owner's answer contradicts it, the same sentence in Configure and in the notice at the start of an extended test. Checked against simulated devices only. Left: seen once in a house with an iHomeManager and a wallbox entry (omarr1000's would do), after a release. Step 3, the proof by power (8594 against the wallbox's own), is not built: it needs a reading of both during a charge.

2026-12-21 20:30 CET: released in 0.1.86 (PyPI, GitHub release, preview mirror). Next: seen in a house with an iHomeManager and a wallbox entry.

2026-12-22 08:44 CET: Maximo101's downloads on 0.1.87 (#786, comment 7929371173): the iHomeManager reads 8552 = 6 (completed), 8049 = 0x55, 8048 = 0xA7, and the AC22E-01 status 6, its session ended at 22:39 UTC; the owner says the iHomeManager manages it. So 8049 is no sign of a charger (the P020 unit, also at 6, read 0xAA); step 1's test 'charger_status_raw truthy or 8049 on' (custom_components/sungrow_modbus/wallbox_manager.py) still catches this house through 8552. Not seen: the wallbox entry's management attribute or the repair there; asked of the owner in the draft reply.

2026-12-22 16:20 CET: seen in a house: Maximo101 (#786, comment of 2026-12-22 09:27 UTC) shows the wallbox's device page saying probably managed by the iHomeManager, and the Repairs notice wallbox_manager_contradicts, because the option No inverter manages this wallbox was on; the owner confirms the iHomeManager manages the AC22E (Sungrow told him so). Steps 1 and 2 verified. Left: step 3 (the proof by power, 8594 against the wallbox's own during a charge), unbuilt. Reply drafted in tmp/replies.md: switch the option off.

2026-12-22 16:07 CET: the verification note is committed in a95e100, not pushed; reply to Maximo101 drafted in tmp/replies.md. Open: step 3, and whether to archive this with step 3 as a task of its own (the maintainer's call).

2026-12-22 16:19 CET: step 3 built, per the maintainer: wallbox_manager.observe_power (run on each wallbox poll through async_poll, custom_components/sungrow_modbus/entry_kinds.py) compares a loaded iHomeManager's charger_power (8594) with the wallbox's charging_power (21308) while it delivers >= 1000 W. Within 10 % (floor 300 W) for 3 polls in a row: state managed, sentence wallbox_manager_ihomemanager_proven (strings.json, german_texts.json), repair where the owner says standalone. iHomeManager under 100 W for 3 polls: its charger is another, no finding from it. A poll that says nothing breaks the row; the verdict is kept in memory until the wallbox entry unloads (async_forget), so a restart starts over. Tests: tests/test_wallbox_manager.py (24 pass). Docs: doc/capability_tests.md; wiki: device-wallbox. Verified on simulated devices only. Next: a house with an iHomeManager and a wallbox entry during a charge (Maximo101's, omarr1000's) after a release.

2026-12-22 16:37 CET: step 3 committed in 12b4450 (make check green, 13925 passed), not pushed. Next: push when asked, release, a charge seen in a house with an iHomeManager and a wallbox entry.

2026-12-22 16:55 CET: step 3 and its help text released in 1.0.1. Next: a charge seen in a house with an iHomeManager and a wallbox entry.

2027-01-01 19:54 CET: #816's house (WS) has an iHomeManager and the wallbox entry, on a release with step 3, but its owner sent no reading of the management attribute, and is asked to leave the entry off while charging, T-378 (Wallbox entry disturbs iHomeManager). The need now names what has to be seen.
<!-- SECTION:NOTES:END -->
