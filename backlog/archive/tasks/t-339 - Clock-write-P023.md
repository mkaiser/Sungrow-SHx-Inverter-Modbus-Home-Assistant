---
id: T-339
title: Clock write P023
status: Hands
assignee: []
created_date: '2026-12-29T15:10:01Z'
updated_date: '2026-12-31T17:12:19Z'
field_updated_at:
  labels: '2026-12-30T07:54:04.032Z'
  content: '2026-12-31T17:12:19.743Z'
labels:
  - integration
  - person
  - firmware
milestone: m-0
dependencies: []
priority: high
ordinal: 190000
workflow_history:
  - at: '2026-12-29T15:10:03Z'
    status: Ready
requires:
  - "hands: the maintainer switches the clock check on and runs an extended test at bar12 (and gerd), not within an hour of the inverter's midnight"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Prove the clock write (5000-5005, CLOCK_CONTROL) on SAPPHIRE-H P023, the most common hybrid firmware (62 diagnoses), at bar12's SH10RT-20; follows T-330 (Clock write P020). Devices wanted row 22.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-29 16:10 CET: maintainer's go (bar12 with leave; maintainer runs the extended test himself). Agent does: read HA and integration version and snapshot (scratchpad only), update to 1.0.12 through the Marketplace if older, restart, check entry loads and ids unchanged, switch on capability_test_clock in the options keeping the other answers, check the Diagnosis tab lists the clock as awaiting. Blocked: bar12's WireGuard tunnel down at 16:02 (ha.py bar12 GET /api/ timed out, no wg interface in the container). Resume: python3 /tmp/claude-sites/ha.py bar12 GET /api/config once the maintainer brings the tunnel up. Not within an hour of the inverter's midnight.

2026-12-30 09:00 CET: bar12 runs 1.0.13b1 since 2026-12-29 18:19 (installed through the Marketplace), so no update is needed. The maintainer switches the clock check on and runs the extended test himself, by hand; guided in the session of 2026-12-29. gerd (SAPPHIRE-H P022) qualifies the same way and is on 1.0.13b1 too. The diagnostics download comes to an agent to ingest.

2026-12-30 11:40 CET: the maintainer's extended run at bar12 on 1.0.13b1 (10:13-10:24 UTC) did not include the clock check: capability_test_clock is not in the entry's options (default off), so the document has the clock as readable ('its registers answered; nothing wrote to them'). Next: switch the option on under Configure > What the capability test may do, then Diagnosis: start in extended mode again (skip completed tests is on, so the rest is skipped).

2026-12-30 13:40 CET: bar12's extended run with the clock switched on (Allowed tests) watched the clock work on P023: the tab's box says unlocked, clock control (raw: bar12-clock-p023-2026-12-30, from a screenshot). The document is not in hand; the maintainer reruns on the next beta and sends it, then CONFIRMED_ON_FIRMWARE gets P023 from it.

2026-12-31 18:00 CET: done. 1.1.0b1's extended runs with the clock at gerd (P022) and bar12 (P023) moved both clocks 59 s and they ran on; both documents committed and P022 and P023 are in CONFIRMED_ON_FIRMWARE[CLOCK_CONTROL] (src/sungrow_modbus/hybrid_inverter/capabilities.py; commit 541d7d4), shipped in 1.1.0.
<!-- SECTION:NOTES:END -->
