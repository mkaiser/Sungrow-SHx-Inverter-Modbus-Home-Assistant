---
type: entity
title: Installation Tobi
tags: [installation, tobi]
created: '2026-12-28'
---

# Installation Tobi

An [SH15T](device-sh-t.md) on [P073](firmware-pearl-h-b000-v000-p073.md) with an [SBH100](device-sbh-battery.md), read
through a [WiNet-S2](device-winet-s.md) on Ethernet with a Modbus proxy before it. Posted in #786 and #832.

- **Daily import (13036) falls behind its total**, standing at 0, 1.8 and 1.9 kWh while the total rose 1 kWh each time;
  daily export keeps up ([the diagnosis](../sources/sh15t-b000v000p073-3p-tobi-anon-386851-battery-sbh100-winet-lan-summary.md)).
- The EMS heartbeat, the PV cut, the global MPP scan and a restart were watched, all through the dongle
  ([the diagnosis](../sources/sh15t-b000v000p073-3p-tobi-anon-386851-battery-sbh100-winet-lan-summary.md)).

## Diagnoses

- [SH15T, B000.V000.P073, Tobi, an SBH100 through a WiNet-S2 and a proxy](../sources/sh15t-b000v000p073-3p-tobi-anon-386851-battery-sbh100-winet-lan-summary.md)
