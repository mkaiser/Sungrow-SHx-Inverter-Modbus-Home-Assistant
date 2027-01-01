---
id: T-379
title: Sparse WiNet-S live values
status: Ready
assignee: []
created_date: '2027-01-01T16:25:56Z'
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
