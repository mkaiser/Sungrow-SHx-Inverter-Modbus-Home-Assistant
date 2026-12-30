---
type: entity
title: PEARL-H_B000.V000.P073
created: '2026-12-21'
tags:
  - firmware
  - pearl-h-b000-v000-p073
---

# PEARL-H_B000.V000.P073

[SH-T](device-sh-t.md) firmware, version 1 `PEARL-H_01011.01.47`, read on [WS](installation-ws.md)'s SH25T and on one anonymous SH20T, each through a
[WiNet-S2](device-winet-s.md), read only, under an [iHomeManager](device-ihomemanager.md), and on an anonymous SH15T
through a WiNet-S2 with **its first capability test** ([the reading](../sources/sh15t-b000v000p073-3p-anonymous-anon-400533-battery-sbh200-winet-lan-summary.md)),
and on a second anonymous SH15T **over RS485, with a capability test and no dongle in the path**, two days after the same
machine was read on [01011.01.30](firmware-pearl-h-01011-01-30.md) ([the reading](../sources/sh15t-b000v000p073-3p-anonymous-anon-150953-battery-sbh100-meter-direct-lan-summary.md))
([first](../sources/sh20t-b000v000p073-3p-anonymous-anon-502300-battery-sungrow-module-summary.md), [second](../sources/sh20t-b000v000p073-3p-anonymous-anon-502300-battery-sungrow-module-2-summary.md)).

- **It answers and refuses as [P071](firmware-pearl-h-b000-v000-p071.md) does**: 6100, 5741, 5744, 2629, 2613, 6227 and 6596
  refused through the dongle, the rest of the layout answering. **Over RS485 every block answers**, 40 of 40, the
  firmware block and meter channel 2 included, which the same machine hung up on while on 01.30
  ([the reading](../sources/sh15t-b000v000p073-3p-anonymous-anon-150953-battery-sbh100-meter-direct-lan-summary.md)).
- **The PV cut works**: [31211](register-31211.md) answers 0x55, and 0xAA took PV from 1838 W to 1 W on the SH15T. **So
  does the global MPP scan** ([30230](register-30230.md)): tracker 1 from 608 V to 222 V. Both are in
  `CONFIRMED_ON_FIRMWARE` (`src/sungrow_modbus/hybrid_inverter/capabilities.py`) ([the reading](../sources/sh15t-b000v000p073-3p-anonymous-anon-400533-battery-sbh200-winet-lan-summary.md)).
- **The [site import limit](register-32998.md) holds**: over RS485 a 3720 W cap took import from 4311 W to 3368 W,
  4344 W after ([the reading](../sources/sh15t-b000v000p073-3p-anonymous-anon-150953-battery-sbh100-meter-direct-lan-summary.md)); through
  the WiNet-S2 a 620 W cap could not be judged on a moving house. In `CONFIRMED_ON_FIRMWARE`.
- **[13080](register-13080.md) counts down** under External EMS: 850, then 839 about 14 s later. **And at 0 it ends a
  charge**: over RS485, 40 written ended a 1249 W charge between 37 and 40 s later, EMS mode set to 0
  ([the reading](../sources/sh15t-b000v000p073-3p-anonymous-anon-150953-battery-sbh100-meter-direct-lan-summary.md)), so P073 is in
  `EMS_HEARTBEAT_CONTROL`. On the SH15T behind a WiNet-S2 the same check left 1251 W charging 66 s later
  ([the reading](../sources/sh15t-b000v000p073-3p-anonymous-anon-400533-battery-sbh200-winet-lan-summary.md)): the
  that house, not the firmware, and not the dongle as such: at [Tobi](installation-tobi.md)'s SH15T, behind a WiNet-S2
  too, a 1250 W charge ended between 39 and 41 s ([the reading](../sources/sh15t-b000v000p073-3p-tobi-anon-386851-battery-sbh100-winet-lan-summary.md)).
- **The feed-in ratio (13088) stores as handed and 13074 follows**: 99 % written, 99.0 % read back, 13074 at 14850 W
  for 15000 W, over RS485 ([the reading](../sources/sh15t-b000v000p073-3p-anonymous-anon-150953-battery-sbh100-meter-direct-lan-summary.md)).
- A restart: stopped in 2 s, running again 129 s after the start command, 145 s at Tobi's.
- **Daily import (13036) fell behind its total** at Tobi's, at 0 and above it ([the reading](../sources/sh15t-b000v000p073-3p-tobi-anon-386851-battery-sbh100-winet-lan-summary.md)). One machine; the
  dongle, the proxy and the firmware are all still possible.
- [33209](register-33209.md)'s days word (33208) refuses its own value, as on P067, P069 and P071.
- **[13074](register-13074.md) stores a written word as handed, and takes it with feed-in limitation off**: at
  [WS](installation-ws.md)'s SH25T the integration wrote word 1060 for 10600 W, and 1060 is what the register held, with
  13087 at 0x55 (#817, [the diagnosis](../sources/sh25t-b000v000p073-3p-ws-anon-059902-battery-sungrow-winet-lan-summary.md)). The SH15T's probe agrees: the held 13000 written back was accepted, and over RS485 the second SH15T's held 15000 too.
- **The discharge windows work**: moved away from now over RS485, the battery went from 3599 W to 0 W and back
  to 1334.5 W ([the third reading of anon-150953](../sources/sh15t-b000v000p073-3p-anonymous-anon-150953-battery-sbh100-meter-rs485-summary.md)); P073 is in `DISCHARGE_SCHEDULE_CONTROL`. Forced discharge
  (1249 W for 1250 W) and the export cap under a discharge held there too.

## Diagnoses

- [SH20T, B000.V000.P073, anonymous, two SBR224 under an iHomeManager](../sources/sh20t-b000v000p073-3p-anonymous-anon-502300-battery-sungrow-module-summary.md)
- [The same, 14 seconds later](../sources/sh20t-b000v000p073-3p-anonymous-anon-502300-battery-sungrow-module-2-summary.md)
- [SH25T, B000.V000.P073, WS, an SBH250 under an iHomeManager](../sources/sh25t-b000v000p073-3p-ws-anon-059902-battery-sungrow-winet-lan-summary.md)
- [SH15T, B000.V000.P073, anonymous, an SBH200 through a WiNet-S2, with a capability test](../sources/sh15t-b000v000p073-3p-anonymous-anon-400533-battery-sbh200-winet-lan-summary.md)
- [SH15T, B000.V000.P073, anonymous, an SBH100 over RS485, with a capability test](../sources/sh15t-b000v000p073-3p-anonymous-anon-150953-battery-sbh100-meter-direct-lan-summary.md)
- [SH15T, B000.V000.P073, Tobi, an SBH100 through a WiNet-S2 and a proxy, with a capability test](../sources/sh15t-b000v000p073-3p-tobi-anon-386851-battery-sbh100-winet-lan-summary.md)
- [SH15T, B000.V000.P073, anonymous, an SBH100 over RS485, the discharge windows watched](../sources/sh15t-b000v000p073-3p-anonymous-anon-150953-battery-sbh100-meter-rs485-summary.md)
