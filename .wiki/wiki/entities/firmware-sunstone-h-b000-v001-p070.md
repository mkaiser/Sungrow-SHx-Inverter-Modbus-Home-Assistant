---
type: entity
title: SUNSTONE-H_B000.V001.P070
tags: [firmware, sunstone-h-b000-v001-p070]
created: '2026-12-21'
---

# SUNSTONE-H_B000.V001.P070

[SH-RS](device-sh-rs.md) firmware. Version 1 reads `SUNSTONE-H_01011.03.70`. Read twice, at
[adelin](installation-adelin.md)'s SH6.0RS through a [WiNet-S](device-winet-s.md)
([the diagnosis](../sources/sh60rs-b000v001p070-1p-adelin-anon-52487650120-battery-sungrow-winet-lan-summary.md)).

- [Register 32998](register-32998.md), the site import limit, **holds**: 1347 W, 728 W under a 720 W cap, 1346 W.
- [Register 13080](register-13080.md), the External EMS heartbeat, **ends a charge**: 40 to 42 s after 40 was written.
- The forced charge acts: 1291 W for 1250 W.
- [Register 13074](register-13074.md) stores a written word as handed.
- [Register 31211](register-31211.md) answers 0x55, and **the PV cut acts**: 976 W, 0 W, 819 W
  ([the second reading](../sources/sh60rs-b000v001p070-1p-adelin-anon-71313193521-battery-sungrow-winet-lan-summary.md)).
- The daily import counter stands at 0 while the lifetime one rises.

## Diagnoses

- [SH6.0RS, B000.V001.P070, adelin, a WiNet-S on Ethernet](../sources/sh60rs-b000v001p070-1p-adelin-anon-52487650120-battery-sungrow-winet-lan-summary.md)
- [SH6.0RS, B000.V001.P070, adelin, the PV cut watched](../sources/sh60rs-b000v001p070-1p-adelin-anon-71313193521-battery-sungrow-winet-lan-summary.md)
