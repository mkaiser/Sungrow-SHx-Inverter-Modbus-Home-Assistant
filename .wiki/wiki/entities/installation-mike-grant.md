---
type: entity
title: Installation Mike Grant
tags: [installation, mike-grant]
created: '2026-12-02'
---

# Installation Mike Grant

An [SH15T](device-sh-t.md) on [P067](firmware-pearl-h-b000-v000-p067.md) with an
[SBH200](device-sbh-battery.md), through a [WiNet-S](device-winet-s.md)2 on Ethernet; beside it an
APsystems micro-inverter, limited to 800 W of export, with its own panels and an AC-side battery
(`user_inputs`).

- The house held **33047 at 30000 W and 33048 at 15000 W**, above the battery's ~2000 W live ceiling,
  which the first capability test (0.1.58) could not write back: outcome 5. 33047 read 2000 W a day
  later; see [the diagnosis](../sources/sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-summary.md)
  and [registers 33047 and 33048](register-33047-and-33048.md).
- The owner disabled the restart for the later runs and means to run it again (issue #786).
- Asked on #786, the owner set a forced-charging window (03:00-03:30, 20 %, every day) and moved the
  discharge window in iSolarCloud; both read back in the registers the integration reads
  ([second](../sources/sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-2-summary.md), [third reading](../sources/sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-3-summary.md)). The forced-charging window
  and the discharge window 02:00-03:00 were left set for a later reading.
- Between the first and second readings the backup reserve (13100) went from 5 % to 60 %, which the owner did
  not mention: a query for the owner.

## Diagnoses

- [SH15T, B000.V000.P067, Mike Grant, through a WiNet-S2 on Ethernet](../sources/sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-summary.md)
- [SH15T, B000.V000.P067, Mike Grant, second reading: the schedules set in iSolarCloud](../sources/sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-2-summary.md)
- [SH15T, B000.V000.P067, Mike Grant, third reading: the discharge window moved again](../sources/sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-3-summary.md)
