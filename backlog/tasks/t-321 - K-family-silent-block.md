---
id: T-321
title: K family silent block
status: Ready
assignee: []
created_date: '2026-12-28T07:12:13Z'
labels:
  - inverter
  - agent
milestone: m-0
dependencies: []
priority: high
ordinal: 177000
workflow_history:
  - at: '2026-12-28T07:12:14Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Give an SH5K-30 its readings and its battery back: one block it never answers empties the whole fast input component.

From the first K-family diagnosis (wiki source page sh5k-30-1p-scotchlinehome-anon-36058321967-battery-unknown-direct-lan-summary, #786, 2026-12-28), over the inverter's own LAN port with a second client polling beside. Read from the document, not reproduced on a device.
- 5720 for 27 (backup and meter phases) timed out 3 of 3 rounds; it is a block of the fast input component (hybrid_inverter/registers.py). Every fast input field is empty in the reading and in 1030 recorded polls, while the dump holds the trackers and the phase: the component is read whole, so the silent block fails the rest, and RefusalMemory (device.py) gives a component that never answered up as silent.
- 13020 (battery voltage) is a fast input field and one of the two the battery capability is asked of (PROBES, capabilities.py), so no battery is granted and the forced charge command, power and every battery entity are missing: the owner's question.
- 13200, 13250, 13265 and 13280 time out too, as on the firmware in ABSENT_ON_FIRMWARE; this machine's version 1 is LCD_SH5K-30_V01_V01_U, with no PEARL or SAPPHIRE prefix.
- 33047, 33048 and 5628 read 0xFFFF and decode to 655350 W and 6553500 W; 5635, 5636, 13087 and 31213 read 65535: fields without a sentinel.
Options to weigh: the 5720 block in a component of its own (as 13200 is), gated for the K family or by the device's answer; a silent block given up per block instead of per component; the K family in ABSENT_ON_FIRMWARE by its version-1 string or by family. The owner's dump and block read test are the test data. Whether forced charging can be written on a K is unknown: nothing was written.
<!-- SECTION:DESCRIPTION:END -->
