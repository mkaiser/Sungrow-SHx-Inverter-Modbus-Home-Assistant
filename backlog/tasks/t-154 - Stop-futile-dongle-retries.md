---
id: T-154
title: Stop futile dongle retries
status: Ready
assignee: []
created_date: '2026-12-02T11:08:42Z'
labels:
  - capability-test
  - agent
milestone: m-0
dependencies: []
ordinal: 40000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Stop the capability test from repeating, run after run, a check that cannot conclude on this device.

At Mike Grant's SH15T (P067, through a WiNet-S2; #786) 31 runs over three days repeated two checks
that can never settle there: the upper bound of 13052 (24 times, each writing ~100 W above the
battery's live ceiling, 'a dongle's readback cannot say whether it was stored') and the
forced-charging window (31 times, 33209 refused with 0x04 every time). The `not_established`
reasons already say 'waiting cannot change' for others; these two lack that verdict, so
`still_missing` keeps them and auto-repeat runs them again. Each retry is a write to a house for
no evidence.

Decide per reason whether waiting can change it (a dongle readback cannot; a 0x04 refusal of the
same word on the same firmware is unlikely to), give those the same 'waiting cannot change' standing,
and test it against the document
`sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan.json`.
<!-- SECTION:DESCRIPTION:END -->
