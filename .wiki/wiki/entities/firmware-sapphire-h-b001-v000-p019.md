---
type: entity
title: SAPPHIRE-H_B001.V000.P019
tags: [firmware, sapphire-h-b001-v000-p019]
created: '2026-12-28'
---

# SAPPHIRE-H_B001.V000.P019

SH-RT firmware in the B001 numbering ([SH-RT](device-sh-rt.md)), one below
[P020](firmware-sapphire-h-b001-v000-p020.md). Version string `SAPPHIRE-H_01011.95.10`. One house, read only: no
write has been watched, so no control is confirmed and [13074](register-13074.md)'s write scale is unmeasured.

- [Register 31211](register-31211.md) reads the sentinel 0xFFFF: no PV cut, as on P020.
- The global MPP scan ([30230](register-30230.md)), the site import limit ([32998](register-32998.md)),
  [13017](register-13017.md), the forced-charging and discharge schedules and the history block (inputs 6101-6826)
  answer over the cable ([ST](../sources/sh10rt-b001v000p019-3p-st-anon-824353-battery-unknown-meter-direct-lan-summary.md)).

## Diagnoses

- [SH10RT, B001.V000.P019, ST, the inverter's own LAN port](../sources/sh10rt-b001v000p019-3p-st-anon-824353-battery-unknown-meter-direct-lan-summary.md)
