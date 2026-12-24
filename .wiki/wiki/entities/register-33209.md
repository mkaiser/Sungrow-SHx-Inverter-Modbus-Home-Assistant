---
type: entity
title: Register 33209 (forced-charging days)
tags: [register, holding, write, forced-charging, capability-test, restore]
created: '2026-11-29'
---

# Register 33209 (forced-charging days)

Holding register 33209 (protocol 33208), beside 33208, the forced-charging schedule's enable: the integration's
`forced_charging_days_raw` (`src/sungrow_modbus/hybrid_inverter/registers.py`, `InverterForcedCharging`). The
capability test writes it to open a forced-charging window and writes it back afterwards.

## It refuses writes on five firmwares, and a refused restore is an outcome 5

| Firmware | What happened | Measured at |
| --- | --- | --- |
| SH-RS [P066](firmware-sunstone-h-b000-v001-p066.md) | refused with 0x04 through the WiNet-S **and over RS485**; the RS485 run found it holding its original value | [icefest](installation-icefest.md) |
| SH-T [P071](firmware-pearl-h-b000-v000-p071.md) | the check's write and the restore's five refused with 0x04 through a WiNet-S: outcome 5 | [ra1k-0](installation-ra1k-0.md) ([the reading](../sources/sh20t-b000v000p071-3p-ra1k-0-anon-94125810090-battery-sbh400-winet-wlan-3-summary.md)) |
| SH-T P071 again | its own word refused with 0x04 by 0x06 and by 0x10, and so were 33215-33219, **over RS485** | [oliver-graf](installation-oliver-graf.md) ([the reading](../sources/sh25t-b000v000p071-3p-oliver-graf-anon-11291759090-battery-sbh400-meter-direct-lan-2-summary.md)) |
| SH-T [P069](firmware-pearl-h-b000-v000-p069.md) | its own word 1 refused with 0x04 by 0x06 and by 0x10 through a WiNet-S, so no window was written | [jusmop](installation-jusmop.md) ([the reading](../sources/sh15t-b000v000p069-3p-jusmop-anon-40178079973-battery-sbr224-winet-wlan-summary.md)) |
| SH-T [P067](firmware-pearl-h-b000-v000-p067.md) | writing 1 refused in all 31 runs over three days, and the original 1 written back refused five times in the first: outcome 5. On 0.1.65 its own word refused by 0x10 too, and 33210 refused ([below](#on-p067-0x10-is-refused-too-and-so-is-33210)) | [Mike Grant](installation-mike-grant.md), through a WiNet-S2 ([the diagnosis](../sources/sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-summary.md)) |
| SH-T [P041](firmware-pearl-h-b001-v001-p041.md) | writing 1 refused in the test, and writing the original 1 back refused five times at the restore of 2026-11-29 12:24: outcome 5 | [Omar](installation-omar.md), through a WiNet-S2 ([the diagnosis](../sources/sh10t-b001v001p041-3p-omar-anon-60905054500-battery-sbh100-direct-lan-summary.md)) |
| SH-T [P038](firmware-pearl-h-b001-v001-p038.md) | writing 1 refused with 0x04 in all 27 attempts over three days; every restore taken | [BiergitKraft](installation-biergitkraft.md), through a WiNet-S2 ([the diagnosis](../sources/sh10t-b001v001p038-3p-biergitkraft-anon-38431301666-battery-sbh100-winet-lan-2-summary.md)) |

Where it could be read afterwards, on a direct link, the refused write had changed nothing. Through a dongle it
cannot be read back, so the restore reports the house possibly changed. At Omar's the block also answered reads
intermittently, mixing answers with 0x04, and the document was read two minutes before the run, so it does not say
what 33209 holds now.

## Sungrow's protocol lists it for the SH-T

The protocol excludes the forced-charging block only on MG5-12RL, SH3-10RL, MG10-25TL and the CX
([V1.1.17](../sources/hybrid-protocol-v1-1-17-summary.md)), so on paper every SH-T has it. Every
SH-T firmware measured refuses the write, and so does SH-RS P066, while SH-RT P020, P022 and P023
take it. On P066 and P071 the refusal came over a cable, so there it is the firmware's own; the enable read 0x55 before every run at every house, so the house's state does not
explain it.

## The app sets it on the SH-T

At [Mike Grant's](installation-mike-grant.md) SH15T on P067, a forced-charging window set in
iSolarCloud (every day, 03:00-03:30, 20 %) read back as 33208 0xAA, 33209 1, 33210-33213 3/0/3/30
and 33214 20 ([the reading](../sources/sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-2-summary.md)). So the block is the schedule's store on PEARL
too, in the layout the integration reads, and *every day* reads 1; only Modbus's write of it is
refused there. What *weekdays* reads is unmeasured on PEARL.

## On P067 0x10 is refused too, and so is 33210

The capability test on 0.1.65 at Mike Grant's wrote 33209 its own word 1 by 0x06 and then by 0x10
([the capability test](../concepts/capability-test.md) asks both where 33209 reads 1):
**both refused with 0x04**. It then wrote the start hour, 33210, by 0x06: refused too, and the
restore's five writes of 33210's original 3 as well, so that run ended in outcome 5 on 33210
([the reading](../sources/sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-4-summary.md)). No Modbus write to the schedule, days or times, by either function code, has
been taken on P067. The run's other 0x04s came and went like a busy dongle's, so one run through a
WiNet-S does not settle this alone; 31 earlier runs refusing 33209 do, and four later ones on 0.1.68. **The refused
writes had changed nothing**: five days later 33210 reads the owner's 3
([the next reading](../sources/sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-5-summary.md)).

So the schedule's controls are gated by `FORCED_CHARGING_CONTROL`, in `CONFIRMED_ON_FIRMWARE` for
P020, P022 and P023 only (`src/sungrow_modbus/hybrid_inverter/capabilities.py`); elsewhere the
schedule shows as read-only sensors. The charge window check stops where 33209 refuses its own
word by both function codes, so it no longer writes a time it cannot put back
(`src/sungrow_modbus/capability_test/effects_schedules.py`).

## Function 0x10 on SH-RT P020, and a refused block is taken in part

At [mkaiser's](installation-mkaiser.md) SH10RT on P020, over the cable, 0x10 was taken on 33209
alone, on 33208-33214 and 33208-33219, and on the weekday discharge windows 33151-33158, as 0x06
is; 33209 took 0 (weekdays) by either, with the schedule off. **A refused block is not all or
nothing**: 33210-33213 with minute 60 in its second word was refused with 0x04, and 33210 was
stored anyway, so the inverter writes word by word and stops at the first it refuses. Anything that
writes a block reads it back and restores after a refusal too
([the test](../sources/mkaiser-block-writes-2026-12-03-summary.md)).

