---
id: T-035
title: Register 13080 meaning
status: Done
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-08T14:24:22Z'
labels:
  - inverter
  - agent
milestone: m-4
dependencies: []
ordinal: 13000
requires:
  - "hands: two reads of 13080 a minute apart at ra1k_0's SH20T"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Find out what register 13080 counts ([the query](../../.wiki/wiki/queries/what-do-the-v1-1-17-only-registers-read.md)); nothing reads or writes it until then.

*Unblocked by*: two reads of it a minute apart at ra1k_0's SH20T.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-08: a lead (wiki: the V1.1.17 query). A Sungrow Logger's VPP heartbeat counts down from ~300 s and the inverters fall back to self-consumption at 0 (code-imstillalive, #786, a screenshot); an SH10T on P038 reports External EMS falling back with no Logger (BiergitKraft). If 13080 is the inverter's countdown, the two reads a minute apart can come from any hybrid in EMS mode 3, not only the SH20T; a third read after a write of 13080 would show whether a write tops it up. Offering a heartbeat in the integration waits on this.

2026-12-08: the committed dumps tie 13080 to EMS mode 3: non-zero in 9 of 76, seven of them at houses in External EMS (303-998, inside the documented 0-1000 s: Omar P041, ra1k-0 P071, code-imstillalive P067), 0 elsewhere but a constant 330 at two mode-0 houses. Cheapest way to the two reads: the diagnosis reads 13080 again 60 s after its dump wherever 13050 is 3, so every mode-3 house answers it without being asked by name.

2026-12-08: answered on the maintainer's SH10RT (P020), with leave: 13080 is the seconds left before External EMS falls back; mode 3 starts it at 20 s, a write restarts it, it counts down once a second, and at 0 the inverter sets 13050 back to 0 itself. Read as the diagnostic sensor ems_heartbeat; wiki register-13080. Writing it from the integration (keeping External EMS alive) is not offered: that is the external EMS's job.
<!-- SECTION:NOTES:END -->
