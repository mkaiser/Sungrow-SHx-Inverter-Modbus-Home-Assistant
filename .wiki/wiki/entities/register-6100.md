---
type: entity
title: Register 6100 (transport probe)
tags: [register, input, transport]
created: '2026-10-29'
---

# Register 6100 (transport probe)

Input 6100 **answers on a cable and is refused through a dongle**. That makes
it the question that decides transport, and every diagnosis's
`connection.winet_restricted_block_6100` records the answer.

A **Modbus proxy forwards it**, so through one the answer describes the
inverter's own path rather than the hop to the proxy. Asked
right after a unit nobody answers on it gets nothing, because the proxy still
holds the link, so it is asked first
([why](../queries/does-a-modbus-proxy-carry-6100.md),
[the reading](../sources/silent-unit-proxy-and-dongle-2026-12-20-summary.md)).

Register 13265 is not a substitute. It names the module that is *fitted*,
not the one in the path, and through a dongle it can answer empty, so it is
wrong in both directions. Report it beside 6100 as a separate fact.

See [transport detection](../concepts/transport-detection.md).
