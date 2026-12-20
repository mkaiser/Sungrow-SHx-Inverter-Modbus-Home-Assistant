---
id: T-218
title: Setup behind proxy
status: Done
assignee:
  - '@claude'
created_date: '2026-12-20T10:57:09Z'
updated_date: '2026-12-20T11:21:25Z'
field_updated_at:
  status: '2026-12-20T11:21:25.229Z'
  assignee: '2026-12-20T11:21:25.229Z'
  content: '2026-12-20T11:21:25.229Z'
labels:
  - integration
  - agent
milestone: m-0
dependencies: []
priority: low
ordinal: 94000
workflow_history:
  - at: '2026-12-20T10:57:09Z'
    status: Ready
  - at: '2026-12-20T10:57:10Z'
    from: Ready
    status: Verify
  - at: '2026-12-20T11:21:25Z'
    from: Verify
    status: Done
requires:
  - "event: 0.1.79 or later runs behind a Modbus proxy in a real Home Assistant, and Firetribe answers on #786"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
See in a real Home Assistant what 0.1.79 changed and only tests and a probe at gerd's have shown.

1. Behind a Modbus proxy (the maintainer's own production entry is one): the *Connection* sensor has a value after a restart, and the pack and the wallbox, where there are any, are there. Read only; nothing from it into the repository but the answer.
2. A Site's Diagnosis page: each inverter's tiles show its name, and the grid's and the battery's arrows in the Site picture point the way the power goes (Firetribe, #786).

From T-216 (Silent unit at setup). Background: .wiki/wiki/concepts/contention.md, .wiki/wiki/queries/does-a-modbus-proxy-carry-6100.md.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-20 12:21 CET: both seen. 1: a throwaway Home Assistant 2026.12.2 with 0.1.79 on the maintainer's proxy reads Connection direct (reads only, entry removed). 2: the Site's arrows and the Diagnosis tiles in the same instance on two simulated inverters; the tiles sat diagonally on a wide screen, fixed (layout revision 17, unreleased). Found: the look for absent devices takes 101 s there, T-219 (Slow setup behind proxy). The maintainer's own installation is still on an older version; updating it is theirs.
<!-- SECTION:NOTES:END -->
