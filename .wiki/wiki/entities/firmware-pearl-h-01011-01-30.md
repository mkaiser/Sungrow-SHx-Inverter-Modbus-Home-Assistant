---
type: entity
title: PEARL-H_01011.01.30
tags: [firmware, pearl-h-01011-01-30]
created: '2026-12-26'
---

# PEARL-H_01011.01.30

An SH-T version 1, version 2 `PEARL-H_03011.01.30`, older than every other PEARL-H read (P067 is `01011.01.41`). Read
once, on an anonymous [SH15T](device-sh-t.md) over RS485 through a Modbus server, with two capability-test runs
([the reading](../sources/sh15t-3p-anonymous-anon-150953-battery-sbh100-meter-direct-lan-summary.md)).
**That machine has since been updated to [P073](firmware-pearl-h-b000-v000-p073.md), and answers all four blocks there**,
over the same wiring ([the reading](../sources/sh15t-b000v000p073-3p-anonymous-anon-150953-battery-sbh100-meter-direct-lan-summary.md)): the
hang-up is this firmware's.

- **13250, 13265, 13280 and 13200 drop the connection**, 3 of 3 rounds, as on the old SH-RT versions
  ([71.21](firmware-sapphire-h-01011-71-21.md) and the others in `ABSENT_ON_FIRMWARE`,
  `src/sungrow_modbus/hybrid_inverter/capabilities.py`), so none of them is asked and its `B000.V000.P0xx` name is never
  read: 2582 alone identifies it.
- [Register 13074](register-13074.md) stores as handed (the no-op probe).
- Watched: the forced charge, the global MPP scan, the site import limit, the EMS heartbeat, backup mode, load control,
  the weekend discharge enable and a restart; 33208 refused with 0x04. The [heartbeat](register-13080.md), the
  [site import limit](register-32998.md) and the [global MPP scan](register-30230.md) are in `CONFIRMED_ON_FIRMWARE`
  under this version-1 string, so any SH-T on it gets those controls.

## Diagnoses

- [SH15T on 01011.01.30, anonymous, over RS485 through a Modbus server](../sources/sh15t-3p-anonymous-anon-150953-battery-sbh100-meter-direct-lan-summary.md)
