---
type: entity
title: Installation ulfben
tags: [installation, ulfben, cluster]
created: '2026-12-18'
---

# Installation ulfben

A master/slave pair of [SH10RT-V112](device-sh-rt.md)s on [P023](firmware-sapphire-h-b001-v000-p023.md), version 1
`01011.95.14` on both by the owner, with an [SBR256](device-sbr-battery.md) behind the master; the slave at unit 2 has
no battery and no meter. Read over the master's own LAN port; evcc and the YAML package poll it day to day
([the cluster posts](../sources/github-ulfben-cluster-2026-11-24-summary.md)).

## Diagnoses

- [SH10RT-V112, B001.V000.P023, ulfben, cluster master over the cable](../sources/sh10rt-v112-b001v000p023-3p-ulfben-anon-35703533520-battery-sbr256-meter-direct-lan-summary.md),
  with a capability test after dark, 2026-12-16

## What it shows

- **The site import limit ([32998](register-32998.md)) is ignored at the master**, measured: a 1330 W cap under the
  test's own forced charge left import at ~1960 W, the word read back. The owner's earlier report, with how the charge
  was commanded unknown, holds. The third cluster where it fails, each with backup mode on
  ([the query](../queries/does-the-import-limit-hold-during-a-forced-charge.md)).
- **The export limit ([13074](register-13074.md)) did not move export** under a manufactured discharge either, with
  feed-in limitation on; its write scale is ×10.
- Forced charge and discharge at 1250 W obeyed exactly; nine of nine readbacks matched.
