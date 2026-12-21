---
id: T-243
title: SG firmware version
status: Event
assignee: []
created_date: '2026-12-21T20:42:41Z'
labels:
  - diagnosis
  - agent
milestone: m-4
dependencies: []
priority: low
ordinal: 106000
requires:
  - "event: an SG diagnosis with a release after 0.1.86"
workflow_history:
  - at: '2026-12-21T20:42:41Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Keep an SG's test results under a version string that changes with a firmware update, once a diagnosis shows an SG has one.

An SG's results are kept under its type code and the ARM and DSP strings, which stay the same over an update (seen on the SH), so an update of an SG does not start its tests again as on every other device (see T-242 (Results kept across firmware)). Since then the SG diagnosis asks for 2582 and 13250 (SG_BANDS, src/sungrow_modbus/dump.py). If an SG answers either: add it to the key in firmware_key of the SG kind, with the one-time reset. If several refuse both: say so in the wiki page firmware-gating and close.
<!-- SECTION:DESCRIPTION:END -->
