---
id: T-154
title: Stop futile dongle retries
status: Verify
assignee:
  - '@claude'
created_date: '2026-12-02T11:08:42Z'
updated_date: '2026-12-02T12:37:51Z'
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

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-02: built. ledger.futile names every check tried MAX_ATTEMPTS times in vain or noted UNCURABLE; auto repeat passes it as Options.futile, so a run started for another check leaves those out too, recorded in conditions.skipped_futile (never as established). An upper bound taken through a known dongle is noted UNCURABLE the first time; an unknown transport falls to the 3-try cap. Verified by unit tests only; live verification: an auto-repeat run behind a WiNet-S that lists skipped_futile.

2026-12-02 13:40 CET: released in 0.1.63 (PyPI, GitHub release). Next: an auto-repeat run behind a WiNet-S on 0.1.63 that lists conditions.skipped_futile, then Done.

2026-12-10 12:52 CET: done. Mike Grant's auto-repeat runs on 0.1.68 behind a WiNet-S2 (the `-lan-5` document) list five checks in conditions.skipped_futile, three runs in a row.
<!-- SECTION:NOTES:END -->
