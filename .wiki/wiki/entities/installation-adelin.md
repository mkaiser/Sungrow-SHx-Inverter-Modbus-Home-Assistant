---
type: entity
title: Installation adelin
tags: [installation, adelin, sbs050]
created: '2026-12-21'
---

# Installation adelin

An [SH6.0RS](device-sh-rs.md) on [P070](firmware-sunstone-h-b000-v001-p070.md) with three
[SBS050](device-sbs-battery.md), read through a [WiNet-S](device-winet-s.md) on Ethernet, with evcc and a WiNet extractor
polling through a proxy (issue #786). Came from the YAML package. Stand-ins `anon-52487650120` (2026-12-21) and
`anon-71313193521` (2026-12-22): one device, two stand-ins, which is T-249 (Stand-in drift).

- The import limit and the External EMS heartbeat did as they were told, in one daylight run.
- The PV cut did as it was told in a second one: 976 W, 0 W, 819 W.

## Diagnoses

- [SH6.0RS, B000.V001.P070, a WiNet-S on Ethernet, with a capability test](../sources/sh60rs-b000v001p070-1p-adelin-anon-52487650120-battery-sungrow-winet-lan-summary.md)
- [SH6.0RS, B000.V001.P070, a WiNet-S on Ethernet, the PV cut watched](../sources/sh60rs-b000v001p070-1p-adelin-anon-71313193521-battery-sungrow-winet-lan-summary.md)
