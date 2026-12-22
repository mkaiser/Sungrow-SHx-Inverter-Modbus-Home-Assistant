---
id: T-244
title: iHomeManager connections per port
status: Ready
assignee: []
created_date: '2026-12-22T07:41:12Z'
labels:
  - ihomemanager
  - agent
milestone: m-4
dependencies: []
priority: low
ordinal: 107000
workflow_history:
  - at: '2026-12-22T07:41:12Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Measure how many Modbus TCP connections an iHomeManager port takes, so the one-connection-a-port rule rests on a reading, not only on Sungrow's document.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Evidence so far: Sungrow's V1.0.2, table 2 (one connection a port, as src/sungrow_modbus/ihomemanager/registers.py records it); Daniel J has 502-504 open at once for several pollers (owner, #786, 2026-12-11); Maximo101 reports one connection at a time (owner, #786, 2026-12-21 22:53 UTC), not measured.
Build: in the iHomeManager diagnosis, while its first connection holds the port, open a second one to the same port and read 8000: answered, refused (reset or closed) or no answer, kept three-valued (a timeout is not a refusal). Then the same against each other port opened in the app. Read only. Record it in the document and on .wiki/wiki/entities/device-ihomemanager.md.
Verify: one owner's run, with the integration's own entry for that unit held off.
<!-- SECTION:PLAN:END -->
