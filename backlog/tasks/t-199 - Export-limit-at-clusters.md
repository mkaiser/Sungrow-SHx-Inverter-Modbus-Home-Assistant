---
id: T-199
title: Export limit at clusters
status: Decision
assignee: []
created_date: '2026-12-18T13:25:58Z'
labels:
  - integration
  - person
  - legacy-ids
milestone: m-1
dependencies: []
priority: medium
ordinal: 80000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide whether a cluster member keeps the export limit (13074) as a control, now that three cluster masters ignored it under a manufactured discharge (fwitten and ulfben on P023, swo14 on .95.03) while every single inverter held it; swo14's master did hold PV export in its first run. Withholding it, as WITHHELD_FROM does for 32998, removes an entity existing users have (legacy ids). Evidence: .wiki/wiki/entities/register-13074.md, .wiki/wiki/sources/sh10rt-v112-b001v000p023-3p-ulfben-anon-35703533520-battery-sbr256-meter-direct-lan-summary.md.
<!-- SECTION:DESCRIPTION:END -->
