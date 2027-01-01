---
type: entity
title: SAPPHIRE-H_01011.51.05
tags: [firmware, sapphire-h-01011-51-05]
created: '2026-12-23'
---

# SAPPHIRE-H_01011.51.05

An SH-RT version 1 of the `51.0x` series, version 2 `SAPPHIRE-H_03011.51.04`. Read twice, read only: on an anonymous SH10RT-V112 over
its own LAN port, attached to #813
([the reading](../sources/sh10rt-v112-3p-anonymous-anon-013954-battery-sbr128-meter-direct-lan-summary.md)),
and on an anonymous SH10RT-20 through a WiNet-S on WiFi, attached to #842 ([the reading](../sources/sh10rt-20-3p-anonymous-anon-357466-battery-unknown-winet-wlan-summary.md)).

- **13250, 13265, 13280 and 13200 time out over the LAN port**, 3 of 3 rounds, every other block answering: as on
  [95.01](firmware-sapphire-h-01011-95-01.md), and the blocks [95.03](firmware-sapphire-h-01011-95-03.md) fails. The YAML
  package's reports said as much of 51.0x (#660, #673); this is the first diagnosis of it. In `ABSENT_ON_FIRMWARE`, so no poll asks for them, and neither does a
  diagnostics download's probe of 13250 (`document_probes.probes_without`); an owner's diagnosis with the raw dump still does.
- **Through a WiNet-S the same three firmware blocks answer, empty**, and 13200 too ([the reading](../sources/sh10rt-20-3p-anonymous-anon-357466-battery-unknown-winet-wlan-summary.md)), so their
  silence belongs to the LAN port.
- **Behind a Modbus proxy that retries, the silent 13250 costs the next read too**, and the entry never set up (#813):
  the proxy holds the link for its second attempt while the integration has moved on.
- 31211 and 13018 read 0xFFFF: no PV cut, no PV power limitation.
- [Register 13074](register-13074.md)'s write scale is unmeasured here; the version before it, [51.04](firmware-sapphire-h-01011-51-04.md), stores a word as handed.

## Diagnoses

- [SH10RT-20 on 01011.51.05, anonymous, a WiNet-S on WiFi](../sources/sh10rt-20-3p-anonymous-anon-357466-battery-unknown-winet-wlan-summary.md)
- [SH10RT-V112 on 01011.51.05, anonymous, the inverter's own LAN port](../sources/sh10rt-v112-3p-anonymous-anon-013954-battery-sbr128-meter-direct-lan-summary.md)
