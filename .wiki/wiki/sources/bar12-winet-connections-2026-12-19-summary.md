---
type: source
title: bar12-winet-connections-2026-12-19.md
source_path: raw/bar12-winet-connections-2026-12-19.md
ingested: '2026-12-19'
created: '2026-12-19'
tags:
  - winet-s
  - sessions
  - tls
  - bar12
---

# How many Modbus connections bar12's WiNet-S serves at once, 2026-12-19

The [WiNet-S](../entities/device-winet-s.md) of [bar12](../entities/installation-bar12.md), read only. Source:
`raw/bar12-winet-connections-2026-12-19.md`.

- **Three at once, and 502 and 516 share them**: the fourth was refused on 502 alone, on 516 alone, and with both in
  turn. TLS gives no further connections.
- A refused connection failed within 61 ms and left the three open ones answering, 9 to 29 ms a read on either port.
- Opening one costs about a second on 516 and under 0.1 s on 502; 30 s after closing, new ones were served.
- Whether another client held one meanwhile is not known, so three is the least. Not measured: the inverter's own LAN
  port, a WiNet-S2, long polling by three clients.
