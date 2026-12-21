---
type: entity
title: SUNSTONE-H_B000.V001.P068
tags: [firmware, sunstone-h-b000-v001-p068]
created: '2026-10-31'
---

# SUNSTONE-H_B000.V001.P068

[SH-RS](device-sh-rs.md) firmware. Only read through a [WiNet-S](device-winet-s.md).

- [Register 31211](register-31211.md) answers 0x55.
- The battery firmware string (13280) carries bytes after its NUL terminator, which the library
  now drops.
- **13042, the high word of the battery's charge total, is one too high** at the one machine read: 8082.1 kWh against the
  battery's own 1528.6 ([the fault](../concepts/a-million-kwh-is-not-a-reading.md)).
- Writes are unmeasured: no capability test on this firmware.

## Diagnoses

- [SH6.0RS, B000.V001.P068, anonymous, a WiNet-S](../sources/sh60rs-b000v001p068-1p-anonymous-anon-17579213881-battery-sbr192-winet-summary.md)
