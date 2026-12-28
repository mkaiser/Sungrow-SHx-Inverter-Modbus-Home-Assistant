---
type: entity
title: Installation jusmop
tags: [installation, jusmop]
created: '2026-12-24'
---

# Installation jusmop

An [SH15T](device-sh-t.md) on [P069](firmware-pearl-h-b000-v000-p069.md) with an [SBR224](device-sbr-battery.md) and
three strings, read through a [WiNet-S](device-winet-s.md) over WLAN, polled by one Home Assistant. Posted in #786.

- **Daily import (13036) and daily export (13045) read 0 while their totals rise**, which the owner reported as two
  entities reading 0; export from PV (13005) counts
  ([the diagnosis](../sources/sh15t-b000v000p069-3p-jusmop-anon-40178079973-battery-sbr224-winet-wlan-summary.md)).
- The PV cut was confirmed and 13074 stores a written word as handed.
- **A second run on release 1.0.9 ended as *a scale finding*** from a forced discharge at 100 %: 10 W against 1250 W
  commanded. The battery did not move; `main` reads that as *nothing moved*. The feed-in ratio write was confirmed
  ([the second reading](../sources/sh15t-b000v000p069-3p-jusmop-anon-40178079973-battery-sbr224-winet-wlan-2-summary.md)).

## Diagnoses

- [SH15T, B000.V000.P069, jusmop, an SBR224 through a WiNet-S](../sources/sh15t-b000v000p069-3p-jusmop-anon-40178079973-battery-sbr224-winet-wlan-summary.md)
- [SH15T, B000.V000.P069, jusmop, second reading: a forced discharge misread as a scale finding](../sources/sh15t-b000v000p069-3p-jusmop-anon-40178079973-battery-sbr224-winet-wlan-2-summary.md)
