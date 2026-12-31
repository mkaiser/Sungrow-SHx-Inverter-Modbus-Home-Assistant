---
id: T-362
title: Clock test confirmation
status: Verify
assignee: []
created_date: '2026-12-31T21:16:02Z'
updated_date: '2026-12-31T21:16:10Z'
field_updated_at:
  content: '2026-12-31T21:16:10.872Z'
labels:
  - integration
  - person
  - firmware
milestone: m-0
dependencies: []
requires:
  - "hands: andreas870 runs 1.1.0's clock test and posts its diagnosis in #833"
priority: low
ordinal: 211000
workflow_history:
  - at: '2026-12-31T21:16:02Z'
    status: Verify
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Close #833 (andreas870: the inverter's clock as a sensor, SH10RT on LAN and SG10RT through a WiNet-S) once the reporter has run 1.1.0's clock test. T-328 (Inverter clock sensor) built it and 1.1.0 ships it; the maintainer asked on 2026-12-30 for the clock test and its diagnosis in the issue. Settled when the diagnosis is posted, ingested (T-061 (Ingest new diagnoses)) and the clock sensor shows on both inverters; then the maintainer closes #833.
<!-- SECTION:DESCRIPTION:END -->
