---
id: T-379
title: Sparse WiNet-S live values
status: Verify
assignee: []
created_date: '2027-01-01T16:25:56Z'
updated_date: '2027-01-01T18:54:45Z'
field_updated_at:
  status: '2027-01-01T17:30:27.474Z'
  assignee: '2027-01-01T17:30:27.474Z'
  content: '2027-01-01T18:54:45.825Z'
labels:
  - inverter
  - agent
  - firmware
milestone: m-0
dependencies: []
priority: high
ordinal: 219000
workflow_history:
  - at: '2027-01-01T16:25:57Z'
    status: Ready
  - at: '2027-01-01T16:38:59Z'
    from: Ready
    status: WIP
  - at: '2027-01-01T17:30:27Z'
    from: WIP
    status: Verify
requires:
  - "event: the SH8.0RT-20's owner runs 1.2.0b2 (#786)"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Keep the live values and the battery where a WiNet-S refuses a few registers of the fast block.

Evidence: an SH8.0RT-20 on SAPPHIRE-H 01011.95.14 (#786, anon-733159, wiki source sh80rt-20-3p-anonymous-anon-733159-battery-sungrow-direct-lan-summary). Its dongle refuses 5115-5116, 5242 and a lone 5631 every round, with exception code 0x00. InverterFastInput (src/sungrow_modbus/hybrid_inverter/registers.py) reads all its blocks in one update, so the refused 5115 costs the trackers, phases, grid power, currents and battery voltage (13020); without 13020 no battery is granted. Replayed from the dump's words. One house of all read so far; a newer dongle firmware may cure it there.

To build:
1. layout.ISOLATE: MPPT4 (5115, 5116), the grid frequency (5242) and the battery current (5631) each in a component of their own, or 5631 read inside the block from 5601, where it answers. A test with this dongle's answers.
2. sungrow_modbus.device.RefusalMemory skips a block refused with 0x02 only: take 0x00 too, so these are not asked on every poll. Check what else reads the code (coordinator.py, features.py, the probes).
3. Only version 1 is readable there, and P023's entries go by the package name: decide whether 01011.95.14 gets them too (export_scale.WRITE_SCALE_ON_FIRMWARE, CONFIRMED_ON_FIRMWARE), since every document with both strings pairs 95.14 with P023.

Done when that house's words give live values and a battery in a test; seen at the owner's after a release.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2027-01-01 17:38 CET: goes into 1.2.0b2 on the maintainer's word: the waiting release run 53164029352 is cancelled and the tag v1.2.0b2 deleted, nothing of it was published. Next: the fix, gate, build, hassfest, tag and push again.

2027-01-01 17:46 CET: steps 1 and 2 built. MPPT4, the grid frequency and the battery current are components of their own (each was a read of its own, so no request more); exception 0x00 three times in a row counts as a refusal, logged at debug. tests/test_sparse_dongle.py sets up an entry on that house's own words with its refusals: live values, battery voltage 193.5 V and the battery are there. Step 3 is left out of 1.2.0b2, proposed as no: a firmware entry rests on a write watched on that exact string, and there the capability test unlocks the controls on the owner's own inverter; the maintainer may decide otherwise. Next: 1.2.0b2, then the owner's word.

2027-01-01 17:48 CET: committed as d72f215; the gate, the build and hassfest run on it. Next: all three green, then tag v1.2.0b2 from tmp/note-1.2.0b2.txt, push with main (the maintainer's yes of 17:38), notify for the pypi approval.

2027-01-01 17:59 CET: the gate on d72f215 was stopped unfinished because T-378 (Wallbox entry disturbs iHomeManager) goes into 1.2.0b2 too; the build and hassfest had passed. It runs anew on both.

2027-01-01 18:12 CET: 1.2.0b2 is tagged at 6b4fb52 and pushed with main (gate 17072 passed, build and hassfest green); release run 53170884608 builds and then waits for the maintainer's pypi approval. Next: once published, to Verify on the owner's word (#786).

2027-01-01 18:30 CET: 1.2.0b2 is published as a pre-release (release run 53170884608, pin-check green). Left: the owner of the SH8.0RT-20 on 1.2.0b2 (#786).

2027-01-01 19:54 CET: the owner's second document (#786, 18:41 UTC) is from 1.1.0, so it does not prove the fix: its dongle refuses the same registers and no battery is granted.
<!-- SECTION:NOTES:END -->
