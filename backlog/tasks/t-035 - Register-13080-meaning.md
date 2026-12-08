---
id: T-035
title: Register 13080 meaning
status: Hands
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-08T12:55:09Z'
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
<!-- SECTION:NOTES:END -->
