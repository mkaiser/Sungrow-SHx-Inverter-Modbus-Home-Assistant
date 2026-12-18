---
type: source
title: sh80rt-v112-b001v000p022-3p-gerd-anon-00267885816-battery-sbr096-wallbox-winet-wlan-4.json
source_path: ../device-diagnosis/results/inverter/sh80rt-v112-b001v000p022-3p-gerd-anon-00267885816-battery-sbr096-wallbox-winet-wlan-4.json
ingested: '2026-12-18'
created: '2026-12-18'
tags:
  - diagnosis
  - sh80rt-v112
  - sapphire-h-b001-v000-p022
  - gerd
  - winet
  - tls
---

# SH8.0RT-V112, B001.V000.P022, gerd, a WiNet-S over TLS 516, fourth reading

Read only, by the maintainer over a VPN in the evening of 2026-12-18 with this tree's scripts
(`--port 516`), the owner's Home Assistant polling. Source:
`device-diagnosis/results/inverter/sh80rt-v112-b001v000p022-3p-gerd-anon-00267885816-battery-sbr096-wallbox-winet-wlan-4.json`.

| | |
| --- | --- |
| Installation | [gerd](../entities/installation-gerd.md) |
| Inverter firmware | [`SAPPHIRE-H_B001.V000.P022`](../entities/firmware-sapphire-h-b001-v000-p022.md) |
| Communication module firmware | `WINET-SV200.001.00.P043` |
| Transport | a [WiNet-S](../entities/device-winet-s.md) on WiFi, port 516 inside TLS; 6100 refused |
| Answered | 176 of 260 fields; 34 of 39 blocks, the same five refused as on 502; one dropped connection, re-opened |
| Moment | dark, Standby (0x1400), battery 1 %, the house importing 234 W |

The battery pack and the [wallbox](../entities/device-wallbox.md) behind the dongle answered inside TLS too.
No capability test.
