---
type: entity
title: Installation kev-wegn
tags: [installation, kev-wegn]
created: '2026-12-13'
---

# Installation kev-wegn

An [SG15RT-P2](device-sg-rt.md) through a WiNet-S2 and an [iHomeManager](device-ihomemanager.md) on
`SV930.001.00.P023`, port 502, which the owner names as the site's EMS, beside an SH10RT-20 with a BYD battery
(the owner's comment, #786). evcc and the YAML package poll the site normally; both were off for the readings.

- **The first P2 model read**: type code `0x2445`, and its power limitation (5007, 5008) refused with 0x04 through
  the WiNet-S2 on 19 runs in 26 hours
  ([the SG's diagnosis](../sources/sg15rt-p2-3p-kev-wegn-anon-53567807193-summary.md)).
- **The first iHomeManager with a capability test**: 8031 refused writes while 8028 was off; 8145 counted only the
  inverters awake; the masked texts at 8645 and 8658 are the two managed inverters' serials
  ([its diagnosis](../sources/ihomemanager-ihomemanager-sv930-001-00-p023-kev-wegn-port502-summary.md)).
- The owner offers a run while the house exports over 1 kW, which in winter needs battery charging switched off on a
  sunny day (#786, 2026-12-12).

## Diagnoses

- [SG15RT-P2, kev-wegn, through a WiNet-S2](../sources/sg15rt-p2-3p-kev-wegn-anon-53567807193-summary.md)
- [iHomeManager, SV930.001.00.P023, kev-wegn, port 502](../sources/ihomemanager-ihomemanager-sv930-001-00-p023-kev-wegn-port502-summary.md)
