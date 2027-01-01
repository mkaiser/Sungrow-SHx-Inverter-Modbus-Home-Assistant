---
type: entity
title: Installation PVSonnenfreund
tags: [installation, pvsonnenfreund]
created: '2026-11-21'
---

# Installation PVSonnenfreund

An [SH10RT-V112](device-sh-rt.md) on [P023](firmware-sapphire-h-b001-v000-p023.md) with an
[SBR096](device-sbr-battery.md), three modules of 20 cells, BCU `SBRBCU-S_22011.01.30`, read by the
owner over the inverter's own LAN port at unit 200. No diagnosis of the hybrid yet; the owner's own block reads
confirm the per-module cell extremes and report two mismatched frames past the cell block
([issue #788](../sources/pvsonnenfreund-sbr096-cell-registers-788-summary.md)).

Also two [S1600S](device-s1600s.md) microinverters on `PEARL-S_03001.02.04`, the first microinverters this project read,
each at unit 1 on port 502.

## Diagnoses

- [S1600S `anon-067133`](../sources/s1600s-pvsonnenfreund-anon-067133-summary.md)
- S1600S `anon-067133`, the power limit changed in the app: [800 W](../sources/s1600s-pvsonnenfreund-anon-067133-2-summary.md), [600 W](../sources/s1600s-pvsonnenfreund-anon-067133-3-summary.md), [800 W again](../sources/s1600s-pvsonnenfreund-anon-067133-4-summary.md)
- [S1600S `anon-335471`](../sources/s1600s-pvsonnenfreund-anon-335471-summary.md)
