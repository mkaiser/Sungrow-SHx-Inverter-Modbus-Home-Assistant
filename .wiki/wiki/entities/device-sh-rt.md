---
type: entity
title: SH-RT hybrid inverters
tags: [inverter, sh-rt, sapphire-h, three-phase]
created: '2026-10-29'
---

# SH-RT hybrid inverters

Sungrow's three-phase residential hybrids: SH10RT, SH10RT-20, SH10RT-V112,
SH8.0RT-V112 (`0x0E0E`; on P023 at [tristangrichard](installation-tristangrichard.md)), SH8.0RT-20 (`0x0E12`, [one house](../sources/sh80rt-20-3p-anonymous-anon-733159-battery-sungrow-direct-lan-summary.md), [read again](../sources/sh80rt-20-3p-anonymous-anon-733159-battery-sungrow-direct-lan-2-summary.md)), SH6.0RT-V112 (`0x0E0D`; with a wallbox at [Josch](installation-josch.md)), SH5.0RT-V112 (`0x0E0C`, [one house](installation-mahagon.md)) and SH6.0RT-20 (`0x0E11`, two houses: [one on P023](../sources/sh60rt-20-b001v000p023-3p-anonymous-anon-430531-battery-sbr064-meter-direct-lan-summary.md), [read again](../sources/sh60rt-20-b001v000p023-3p-anonymous-anon-430531-battery-sbr064-meter-direct-lan-2-summary.md), [the other on P022](../sources/sh60rt-20-b001v000p022-3p-anonymous-anon-451320-battery-sbr128-meter-direct-lan-summary.md)) in this corpus. The firmware family is `SAPPHIRE-H`. Most of what
the integration knows was measured on these.

## What is established

- **Identity.** Register 5000 reports the device type code (for example
  `0x0E0E` on the SH8.0RT-V112), and 5002 reports the output type: 0 single,
  1 3P4L, 2 3P3L. Ask the inverter rather than inferring from the model
  name. `src/sungrow_modbus/hybrid_inverter/registers.py`.
- **Unit id.** The inverter is usually unit 1. A cluster slave answers on
  unit **2**; see [identify by what answers](../concepts/identify-by-what-answers.md)
  and the [fwitten](installation-fwitten.md) pair.
- **Firmware decides what exists.** The same two inverters answer 31211 with
  the sentinel on [01011.95.03](firmware-sapphire-h-01011-95-03.md) and with
  0x55 on [P023](firmware-sapphire-h-b001-v000-p023.md); see
  [firmware gating](../concepts/firmware-gating.md).
- **MPPT3/4 answer 0xFFFF** on an SH10RT. Through a WiNet-S the same
  registers answer 0; see [zero means absent](../concepts/zero-means-absent.md).
- **Daily PV generation (13002) counts DC**, and is exactly direct consumption + battery charge from PV +
  export from PV; the integration's *MPPTn energy* (V x I over the polls) runs 1-2 % under it on the cable, on
  P020 and P022 ([six days at two houses](../sources/mppt-energy-days-2026-11-26-summary.md)).
- **Register 13074 writes in tens of watts** on every B001 firmware measured;
  see [register 13074](register-13074.md).
- **Inputs 2612 and 2628 come back in a padded frame**; see
  [padded frames](../concepts/padded-frames.md).
- **Few simultaneous sessions**, and 90 s of quiet to recover; see
  [contention](../concepts/contention.md).
- **A Modbus stop and start.** About 2 s to stopped. 3 to 4 minutes back to
  `0x0040 Running` in daylight and over six at night, then up to 20 s to
  generate; see [register 13000](register-13000.md) and the
  [capability test](../concepts/capability-test.md).
- **The site import limit, [register 32998](register-32998.md), reads 2000 (20.00 kW)** on every
  SH-RT diagnosed but three: [peter-sm](installation-peter-sm.md), whose owner sets it, and, at 1000 (10.00 kW),
  [ulfben](installation-ulfben.md)'s master and
  [an anonymous SH10RT on P023](../sources/sh10rt-b001v000p023-3p-anonymous-anon-725337-battery-unknown-meter-direct-lan-summary.md);
  who set those is not on record. On P020 it holds during a forced charge
  ([the run](../sources/mkaiser-import-limit-2026-11-07-summary.md)); at [fwitten](installation-fwitten.md)'s cluster on P023 it
  does not, on either unit ([the run](../sources/fwitten-import-limit-cluster-2026-11-24-summary.md)), and on one SH10RT-V112 it does not, by its owner's report;
  [open](../queries/does-the-import-limit-hold-during-a-forced-charge.md).
- **Inverter-reported load misses another generator.** `load_power` is the
  inverter's own output plus grid import; see
  [external generator](../concepts/external-generator.md).
- **The daily counters reset together**, at the inverter's own midnight: eight of them fell to
  zero in one one-minute poll on an SH10RT on P020, with none left standing
  ([eight in one poll](../sources/mkaiser-midnight-reset-answered-2026-11-20-summary.md)). One
  device, one reset, so a staggered reset elsewhere is not ruled out -- which is why
  `daily_consumed_energy` keeps its floor at zero
  (`src/sungrow_modbus/hybrid_inverter/derived.py`).
- **`daily_consumed_energy` gets its `last_reset` from that fall**, in the poll where the counters
  begin again, and the long-term statistics book the new day as the state, with no negative hour
  and nothing set again by a restart of Home Assistant, at an SH10RT and an SH8.0RT-V112
  ([the midnight](../sources/daily-reset-midnight-2026-11-26-summary.md)).

## Diagnoses

Every SH-RT diagnosis is listed in the index (`.wiki/wiki/index.md`) under Sources.
The ones with a capability test:
[mkaiser](installation-mkaiser.md), [gerd](installation-gerd.md),
[bar12](installation-bar12.md), [fwitten](installation-fwitten.md),
[peter-sm](installation-peter-sm.md), [Rittek](installation-rittek.md), [firetribe](installation-firetribe.md), whose SH6.0RT-V112 obeyed the
forced charge (1248 W for 1250 W) and discharge over eight runs ([third reading](../sources/sh60rt-v112-b001v000p023-3p-firetribe-anon-563360-battery-sbr096-meter-direct-lan-3-summary.md)), and an [anonymous SH10RT on P023](../sources/sh10rt-b001v000p023-3p-anonymous-anon-725337-battery-unknown-meter-direct-lan-summary.md) (outcome 0: forced discharge 1246 W, watched 1250 W export cap 2502.5 → 1243.5 W, discharge windows obeyed, 13052 refused 10100 W). Read only:
[mahagon](installation-mahagon.md), [robbensonmio](installation-robbensonmio.md),
[ST](installation-st.md) (an SH10RT on [P019](firmware-sapphire-h-b001-v000-p019.md)),
[Oliver Schlecht](installation-oliver-schlecht.md) (an SH8.0RT, `0x0E02`, on [95.01](firmware-sapphire-h-01011-95-01.md)),
[TheSimpleZ](installation-thesimplez.md) (an SH10RT-V112 on [71.21](firmware-sapphire-h-01011-71-21.md)),
[JP](installation-jp.md) (an SH10RT-V112 on [51.04](firmware-sapphire-h-01011-51-04.md), whose heartbeat, import
limit, charge window and discharge windows all did as told),
and others published as `anonymous`, among them an SH10RT-V112 on [51.05](firmware-sapphire-h-01011-51-05.md) (#813).
On all of those older version-1 series, 13200, 13250, 13265 and 13280 time out, as on
[95.03](firmware-sapphire-h-01011-95-03.md).

## What Sungrow's datasheet adds

From the datasheet V17 of 2022 ([summary](../sources/sh-rt-v17-and-sh8-10rs-v2-datasheets-summary.md)), not measured here:

- **The battery side is rated above the AC side**: 7500 W charging and 6000 W discharging on an SH5.0RT, 9000 and 7200 W
  on an SH6.0RT, 10600 W both ways on the SH8.0RT and SH10RT, at no more than 30 A. Register 5628, the *BDC rated power*,
  reads the AC rating instead ([registers 33047 and 33048](register-33047-and-33048.md)).
- It gives the battery 150 to 600 V, which leaves out the SBR064 (108-146 V) that Sungrow's later
  [SBR manual](../sources/sbr064-256-user-manual-ver22-summary.md) allows.
- Up to five run in parallel, all of one type; in Germany two without ripple control. The
  [manual Ver24](../sources/sh-rt-sh-t-sh-rs-user-manuals-summary.md) repeats the five in its data table and says two in its text.
- One DO relay, where the SH8.0/10RS has two.

## What Sungrow's manual adds

From the manual Ver24 of 2025-03 ([summary](../sources/sh-rt-sh-t-sh-rs-user-manuals-summary.md)), not measured here:

- **The network port is off by default "starting from version 95.05"**, and an update on site leaves it as it was. So a
  newer inverter may refuse its own LAN port until Sungrow or an installer opens it. The manual does not say how. The
  number fits Version 1 (`SAPPHIRE-H_01011.95.xx`), which is this page's reading of it.
- **An emergency charge ignores every discharge command.** It starts 3 % under the minimum SoC, at a battery
  under-voltage warning or at the battery's own request, and ends 1 % under the minimum.
- **Without its meter** the inverter charges but may not discharge, and the feed-in limit has no effect.
- The SBR064 and the SBH150-350 need `SAPPHIRE-H_B001.V000.P007` or newer, the SBR096-256 `B000.V000.P005`.
- An EV charger only with the -20 models, and then no second hybrid in parallel.
