---
type: entity
title: Register 13080 (External EMS heartbeat)
tags: [register, holding, ems, heartbeat]
created: '2026-12-08'
---

# Register 13080 (External EMS heartbeat)

Holding register 13080, listed only by [V1.1.17](../sources/hybrid-protocol-v1-1-17-summary.md) as
"External EMS heartbeat, 0-1000 s, default 20 s", read-write. On P020, P022, P023, the SH-RT's version 1 51.04, 95.01 and 95.03 ([Rittek](../sources/sh80rt-v112-3p-rittek-anon-763725-battery-sbr096-meter-direct-lan-summary.md): a 1249 W charge ended 43 to 45 s after 40 s), the SH-RS's P070 and the SH-T's version 1 01.30, where a write was
watched, it is the number *External EMS heartbeat*, 1-1000 s (`Capability.EMS_HEARTBEAT_CONTROL`,
`EmsHeartbeatNumber` in `custom_components/sungrow_modbus/number.py`), refused outside External EMS and VPP, where the
inverter drops the word; elsewhere it is the diagnostic sensor `ems_heartbeat`
([firmware gating](../concepts/firmware-gating.md)). An entry from before the number
existed kept that sensor, unavailable beside the working number; setup removes it once the number is there
(`_async_remove_replaced_twins` in `custom_components/sungrow_modbus/__init__.py`). What writing 0 does is not measured, so the number does not offer it.

The capability test's [EMS heartbeat check](../concepts/capability-test.md) is the watched write another firmware
needs: a charge under External EMS that only 13080 ends.

## What the hardware does

**It is the seconds left before External EMS falls back to self-consumption**, measured on the
maintainer's SH10RT on [P020](firmware-sapphire-h-b001-v000-p020.md)
([the test](../sources/mkaiser-ems-heartbeat-2026-12-08-summary.md)):

- Writing EMS mode 3 (13050) starts it at the documented 20 s.
- A written word restarts it from that word; it counts down once a second.
- At 0 the inverter sets 13050 back to 0 itself, and 13000 leaves 0x4000 (External EMS) for Running.
- In any other EMS mode it reads 0, and a word written to it is accepted and not held.

- **900 is taken** (the documented range is 0-1000 s), and a shorter word written mid-count takes over.
- **P023 does the same**: 40 written at bar12 ended a 1250 W charge 40 to 42 s later, 13050 back to 0 by itself
  ([the check](../sources/bar12-ems-heartbeat-2026-12-18-summary.md)), as on P020 the same night
  ([the check](../sources/mkaiser-ems-heartbeat-check-2026-12-18-summary.md)). Through a WiNet-S too, 39 to 41 s at [Josch](installation-josch.md)
  ([the diagnosis](../sources/sh60rt-v112-b001v000p023-3p-josch-anon-120547-battery-sbr096-winet-lan-summary.md)).
- **So does P022**: at gerd the same charge was over 38 to 40 s after the write ([the check](../sources/gerd-ems-heartbeat-2026-12-19-summary.md)).
- **So does the SH-RS's [P070](firmware-sunstone-h-b000-v001-p070.md)**, through a WiNet-S: over 40 to 42 s after 40 was written ([the check](../sources/sh60rs-b000v001p070-1p-adelin-anon-524876-battery-sungrow-winet-lan-summary.md)).
- **Set from Home Assistant it does the same**: 40 written by the number on P020 ended a 1500 W charge after 41 s
  ([the number](../sources/mkaiser-ems-heartbeat-number-2026-12-19-summary.md)).
- **A charge command runs under it and ends with it**: 13052 = 1000 W, 13051 = 0xAA and 13050 = 3 charged the pack
  at 1000 W, and at 0 the inverter cleared 13051 to 0xCC and 13052 to 0 as well as 13050
  ([the charge](../sources/mkaiser-ems-charge-2026-12-14-summary.md)).

So an external EMS has to write 13080 again before it runs out, or the inverter leaves External EMS; and a charge
started this way is ended by the inverter, with nothing needed from whoever started it.
That fits the diagnoses: the eleven dumps where it is non-zero are eight in EMS mode 3, each a
different value between 303 and 998, and three in mode 0, two reading 330 and one 599
([the V1.1.17 registers](../queries/what-do-the-v1-1-17-only-registers-read.md)), and an SH10T owner's
report of a fallback from External EMS
([BiergitKraft](../sources/sh10t-b001v001p038-3p-biergitkraft-anon-384313-battery-sbh100-winet-lan-2-summary.md)).

**It runs in VPP (13050 = 4) as well**, and that is how iSolarCloud's rapid charge works: VPP with a charge command
at the asked power, under a heartbeat the cloud tops up to 600 every five minutes; to end it the cloud stops, and
600 s later the inverter clears mode, command and power itself. 33145-33148 copy the countdown, the mode, the command
and the power (0.01 kW) meanwhile ([the rapid charge](../sources/mkaiser-rapid-charge-2026-12-14-summary.md)).

On an [SH-T on P073](firmware-pearl-h-b000-v000-p073.md) under an iHomeManager it read 850 and, about 14 s later, 839
([the second reading](../sources/sh20t-b000v000p073-3p-anonymous-anon-502300-battery-sungrow-module-2-summary.md)): it counts down there too. The same machine read 995 and, 6 s later, 985 that evening, with a forced discharge of ~1 kW commanded, though its owner had
"Sungrow EMS" disabled: the manager still wrote it ([the reading](../sources/sh20t-b000v000p073-3p-maximo101-anon-502300-battery-sungrow-winet-lan-summary.md)). An SH10T on P041
under External EMS read 828 once ([the reading](../sources/sh10t-b001v001p041-3p-omar-anon-609050-battery-sbh100-winet-lan-2-summary.md)). What it does at 0 there is unwatched.

**On an SH15T on [PEARL-H 01.30](firmware-pearl-h-01011-01-30.md)**, over RS485, the capability test's check: 40 written under External EMS ended
a 1249 W charge 40 to 43 s later, and the inverter set its EMS mode to 0 ([the reading](../sources/sh15t-3p-anonymous-anon-150953-battery-sbh100-meter-direct-lan-summary.md)).

**On an SH15T on [PEARL-H 01.31](firmware-pearl-h-01011-01-31.md)**, through a WiNet-S, the same check: 40 written
ended a 1249 W charge between 42 and 44 s later ([the reading](../sources/sh15t-3p-brucesm-anon-307672-battery-sbh400-winet-wlan-summary.md)).

**On an SH10RT-V112 on [51.04](firmware-sapphire-h-01011-51-04.md)**, over the cable behind a proxy, the same check: a
1255 W charge ended 39 to 41 s after 40 was written, EMS mode set to 0 ([the reading](../sources/sh10rt-v112-3p-jp-anon-035020-battery-sbr128-meter-winet-lan-summary.md)).

**On an SH15T on [P073](firmware-pearl-h-b000-v000-p073.md)**, over RS485, the same check: 40 written ended a 1249 W
charge between 37 and 40 s later, EMS mode set to 0 ([the reading](../sources/sh15t-b000v000p073-3p-anonymous-anon-150953-battery-sbh100-meter-direct-lan-summary.md)).
P073 is in `EMS_HEARTBEAT_CONTROL`. The same on a third SH15T on P073 through a WiNet-S2: a 1250 W charge ended between 39 and
41 s ([Tobi](../sources/sh15t-b000v000p073-3p-tobi-anon-386851-battery-sbh100-winet-lan-summary.md)).

**On another SH15T on P073, through a WiNet-S2, the check did not end the charge**:
40 written under External EMS, and the battery still charged 1251 W 66 s later ([the reading](../sources/sh15t-b000v000p073-3p-anonymous-anon-400533-battery-sbh200-winet-lan-summary.md)). The default 20 s
alone would have ended it sooner. The firmware falls back at 0 (above), so there the count was written up again by
something else in the house (an iHomeManager wrote it on a third P073 machine, above), or the write of 13080
never reached the inverter through that dongle (at Tobi's one did).

Measured on P020, P022, P023, the SH-RT's version 1 51.04 and 95.01 (an anonymous SH10RT-V112 through a WiNet-S, a 1255 W charge ended 39 to 41 s after 40 s: [the diagnosis](../sources/sh10rt-v112-3p-anonymous-anon-927333-battery-sbr096-winet-wlan-summary.md)), the SH-RS's P070 and the SH-T's P073 and version 1 01.30 and 01.31 only (VPP and the cloud's charge on P020 alone); the SH-T's other firmware, and the 330 and 599 in mode 0, are not.
