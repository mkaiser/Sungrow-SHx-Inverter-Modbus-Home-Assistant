---
id: T-031
title: SG per-string words
status: Hands
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-18T22:43:45Z'
labels:
  - inverter
  - agent
milestone: m-4
dependencies: []
priority: medium
ordinal: 9000
requires:
  - "hands: an SG-RT owner's reading of each string's current beside a recording under load"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
The SG15RT's power limit is a control (a number, 0-110 % of the rating), on the one type code, ARM and DSP where a write was watched; the maintainer's decision ([SG-RT](../../.wiki/wiki/entities/device-sg-rt.md)).

Left: which string each per-string word (7013, 7015, 7016) is, and its scale. Further firmware for the control comes from T-119 (SG capability test).

*Unblocked by*: an SG-RT owner's reading of each string's current beside a recording under load.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-03 18:50 CET: the recording half arrived (nicklas-la's SG15RT, 2026-12-03): reads under load in `.wiki/raw/nicklas-la-sg15rt-recording-2026-12-03.md`; per-string words 7013/7015/7016 move, their mapping and scale open. The limitation write still waits on T-119 (SG capability test).

2026-12-18 CET: the SG15RT's power limitation obeyed once (nicklas-la, through a WiNet-S, BERYL-S): 2026-12-04 09:12 UTC, 627 W limited to 295 W under 2.1 %, the output back after; readback matched on ten runs, the setting restored every time (.wiki/wiki/sources/sg15rt-3p-nicklas-la-anon-40465845536-6-summary.md). One firmware triple and one transport.

2026-12-18 23:34 CET: the maintainer chose the control now, on the watched firmware alone. Built: the number Power limit (string_inverter/firmware.py, number.py), writing the switch on and then the setting, reading back twice for a dongle's cache, refusing while a test runs. No switch: writing the limitation off has never been watched. Not released yet; nicklas-la's SG15RT is the one to try it.

2026-12-18 23:43 CET (close): committed as 2f12677, not pushed. Next: the release after 0.1.75, then nicklas-la sets a limit in daylight and watches the output. Their old sensor Power limit is no longer provided there; the number replaces it.
<!-- SECTION:NOTES:END -->
