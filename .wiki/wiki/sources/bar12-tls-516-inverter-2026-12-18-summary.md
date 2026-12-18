---
type: source
title: bar12-tls-516-inverter-2026-12-18.md
source_path: raw/bar12-tls-516-inverter-2026-12-18.md
ingested: '2026-12-18'
created: '2026-12-18'
tags:
  - winet-s
  - tls
  - bar12
---

# bar12's inverter over TLS 516 and over 502, 2026-12-18

The [WiNet-S](../entities/device-winet-s.md) of [bar12](../entities/installation-bar12.md) (SH10RT-20), read only,
unit 1, one port after the other. Source: `raw/bar12-tls-516-inverter-2026-12-18.md`.

- **The inverter answers unit 1 inside TLS on 516 exactly as on 502**: 34 of the 39 blocks the integration polls,
  the same five refused with 0x02, and the same 1070 addresses of the diagnosis's dump. Nothing timed out.
- **The [wallbox](../entities/device-wallbox.md)'s first-register rule does not hold here**: the dump's reads start
  anywhere, and every start was answered or refused.
- TLS cost nothing that shows: 82 s against 77 s.
- Not tried: a write, the battery's unit 2, a house with 502 switched off, another firmware.
