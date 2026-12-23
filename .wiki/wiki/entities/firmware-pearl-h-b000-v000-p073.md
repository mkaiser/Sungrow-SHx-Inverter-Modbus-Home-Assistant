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
[WiNet-S2](device-winet-s.md), read only, under an [iHomeManager](device-ihomemanager.md)
([first](../sources/sh20t-b000v000p073-3p-anonymous-anon-50230006211-battery-sungrow-module-summary.md), [second](../sources/sh20t-b000v000p073-3p-anonymous-anon-50230006211-battery-sungrow-module-2-summary.md)).

- **It answers and refuses as [P071](firmware-pearl-h-b000-v000-p071.md) does**: 6100, 5741, 5744, 2629, 2613, 6227 and 6596
  refused through the dongle, the rest of the layout answering.
- **[31211](register-31211.md) answers 0x55** and [32998](register-32998.md) reads 43.47 kW, but no write has been watched on P073,
  so both stay readings here (`CONFIRMED_ON_FIRMWARE` in `src/sungrow_modbus/hybrid_inverter/capabilities.py`).
- **[13080](register-13080.md) counts down** under External EMS: 850, then 839 about 14 s later.
- **[13074](register-13074.md) stores a written word as handed, and takes it with feed-in limitation off**: at
  [WS](installation-ws.md)'s SH25T the integration wrote word 1060 for 10600 W, and 1060 is what the register held, with
  13087 at 0x55 (#817, [the diagnosis](../sources/sh25t-b000v000p073-3p-ws-anon-05990242001-battery-sungrow-winet-lan-summary.md)).

## Diagnoses

- [SH20T, B000.V000.P073, anonymous, two SBR224 under an iHomeManager](../sources/sh20t-b000v000p073-3p-anonymous-anon-50230006211-battery-sungrow-module-summary.md)
- [The same, 14 seconds later](../sources/sh20t-b000v000p073-3p-anonymous-anon-50230006211-battery-sungrow-module-2-summary.md)
- [SH25T, B000.V000.P073, WS, an SBH250 under an iHomeManager](../sources/sh25t-b000v000p073-3p-ws-anon-05990242001-battery-sungrow-winet-lan-summary.md)
