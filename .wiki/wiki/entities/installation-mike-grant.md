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
- Between the first and second readings the backup reserve (13100) went from 5 % to 60 %: the owner set it by
  hand, to charge the battery for later tests (#786).
- **A capability test on 0.1.65** (2026-12-04, the restart included again, the app's forced charging off): 33209
  refused its own word by 0x10 as by 0x06, and 33210 refused a new start hour and then its original 3 at the
  restore, so the run ended in outcome 5 and raised a repair for `forced_charging_start_1_hour` (value 3). Most
  writes taken in the first run were refused with 0x04 in this one, a read of 13074 too, while their restores
  were taken: the busy-dongle pattern ([the reading](../sources/sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-4-summary.md)).
- **Four runs on 0.1.68** (2026-12-09, at night) put everything back. 33210 reads the owner's 3, so the repair above was
  about nothing. The [site import limit](register-32998.md) held; the forced discharge did nothing, the battery at
  its [backup reserve](register-13100.md) (30 %); and the battery gave 10.7 kW against an assumed ceiling of 2 kW
  ([the reading](../sources/sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-5-summary.md)).
- **45 runs on auto repeat** (2026-12-12 to 2026-12-13), after the owner charged the battery up: the export cap held
  by day and in the evening, and the forced discharge, the forced charge and the PV cut did as told. The house's
  15000 W in 33048 and 13052 stayed unwritten, above the battery's live limits
  ([the reading](../sources/sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-6-summary.md)).

## Diagnoses

- [SH15T, B000.V000.P067, Mike Grant, through a WiNet-S2 on Ethernet](../sources/sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-summary.md)
- [SH15T, B000.V000.P067, Mike Grant, second reading: the schedules set in iSolarCloud](../sources/sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-2-summary.md)
- [SH15T, B000.V000.P067, Mike Grant, third reading: the discharge window moved again](../sources/sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-3-summary.md)
- [SH15T, B000.V000.P067, Mike Grant, fourth reading: a capability test on 0.1.65](../sources/sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-4-summary.md)
- [SH15T, B000.V000.P067, Mike Grant, fifth reading: four runs on 0.1.68](../sources/sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-5-summary.md)
- [SH15T, B000.V000.P067, Mike Grant, sixth reading: 45 runs, the export cap watched](../sources/sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-6-summary.md)
