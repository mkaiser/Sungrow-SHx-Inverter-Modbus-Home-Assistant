---
id: T-339
title: Clock write P023
status: Ready
assignee: []
created_date: '2026-12-29T15:10:01Z'
updated_date: '2026-12-29T15:15:27Z'
field_updated_at:
  content: '2026-12-29T15:15:27.695Z'
labels:
  - integration
  - agent-live
  - firmware
milestone: m-0
dependencies: []
priority: high
ordinal: 190000
workflow_history:
  - at: '2026-12-29T15:10:03Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Prove the clock write (5000-5005, CLOCK_CONTROL) on SAPPHIRE-H P023, the most common hybrid firmware (62 diagnoses), at bar12's SH10RT-20; follows T-330 (Clock write P020). Devices wanted row 22.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-29 16:10 CET: maintainer's go (bar12 with leave; maintainer runs the extended test himself). Agent does: read HA and integration version and snapshot (scratchpad only), update to 1.0.12 through the Marketplace if older, restart, check entry loads and ids unchanged, switch on capability_test_clock in the options keeping the other answers, check the Diagnosis tab lists the clock as awaiting. Blocked: bar12's WireGuard tunnel down at 16:02 (ha.py bar12 GET /api/ timed out, no wg interface in the container). Resume: python3 /tmp/claude-sites/ha.py bar12 GET /api/config once the maintainer brings the tunnel up. Not within an hour of the inverter's midnight.
<!-- SECTION:NOTES:END -->
