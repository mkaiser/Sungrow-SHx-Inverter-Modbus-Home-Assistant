---
type: entity
title: SH-RS hybrid inverters
tags: [inverter, sh-rs, sunstone-h, single-phase]
created: '2026-10-31'
---

# SH-RS hybrid inverters

Sungrow lists the WiNet-S2 alone for the SH8.0/10RS and the SH5.0/6.0RS-20, and either module for the SH3.0-6.0RS
([the manual](../sources/winet-s-s2-user-manual-ver12-summary.md)), so "WiNet-S" at an SH10RS below is the S2.

The single-phase hybrids, SH3.0RS to SH10RS, on firmware family `SUNSTONE-H`. Fourteen diagnoses in
the corpus, ten of them named for a [WiNet-S](device-winet-s.md), two more measured behind
one and two over RS485: an anonymous
[SH10RS](../sources/sh10rs-b000v002p059-1p-anonymous-anon-272416-battery-sungrow-winet-lan-summary.md) on
[`SUNSTONE-H_B000.V002.P059`](firmware-sunstone-h-b000-v002-p059.md) with an SBR, an
[SH6.0RS](../sources/sh60rs-b000v001p068-1p-anonymous-anon-175792-battery-sbr192-winet-summary.md)
on [`SUNSTONE-H_B000.V001.P068`](firmware-sunstone-h-b000-v001-p068.md) with an
[SBR192](device-sbr-battery.md), and [Jam3s97](installation-jam3s97.md)'s
[SH10RS](../sources/sh10rs-b000v002p065-1p-jam3s97-anon-351225-battery-sbh300-winet-lan-summary.md)
on [`SUNSTONE-H_B000.V002.P065`](firmware-sunstone-h-b000-v002-p065.md) with an
[SBH](device-sbh-battery.md), and [bleughb](installation-bleughb.md)'s AC-coupled
[SH10RS](../sources/sh10rs-b000v002p057-1p-bleughb-anon-921005-battery-sungrow-winet-wlan-summary.md) on
[`SUNSTONE-H_B000.V002.P057`](firmware-sunstone-h-b000-v002-p057.md) with an SBH250, and [brendan](installation-brendan.md)'s
[SH10RS](../sources/sh10rs-b000v002p067-1p-brendan-anon-013621-battery-sungrow-winet-lan-summary.md) on
[`SUNSTONE-H_B000.V002.P067`](firmware-sunstone-h-b000-v002-p067.md) with two SBR224, and
[Maximo101](installation-maximo101.md)'s
[SH10RS](../sources/sh10rs-b000v002p067-1p-maximo101-anon-096514-battery-sungrow-direct-lan-summary.md)
on the same firmware with two SBR192, read
[again two days later](../sources/sh10rs-b000v002p067-1p-maximo101-anon-096514-battery-sungrow-direct-lan-2-summary.md), and [bigz2012](installation-bigz2012.md)'s
[SH10RS](../sources/sh10rs-b000v002p067-1p-bigz2012-anon-100029-battery-sungrow-winet-lan-summary.md)
on the same firmware again with two SBR224 and the PV cut confirmed, read
[again on P073](../sources/sh10rs-b000v002p073-1p-bigz2012-anon-100029-battery-sungrow-winet-lan-summary.md) with the cut confirmed there too. And
[icefest](installation-icefest.md)'s SH6.0RS on
[`SUNSTONE-H_B000.V001.P066`](firmware-sunstone-h-b000-v001-p066.md) with an SBR192, read twice
in ten minutes: through a [WiNet-S](../sources/sh60rs-b000v001p066-1p-icefest-anon-857531-battery-sbr192-winet-lan-summary.md) and
[over RS485](../sources/sh60rs-b000v001p066-1p-icefest-anon-857531-battery-sbr192-meter-direct-lan-summary.md), the first SH-RS read on a direct link.
And [KuzonCode](installation-kuzoncode.md)'s
[SH10RS](../sources/sh10rs-b000v002p073-1p-kuzoncode-anon-290017-battery-sbh300-winet-wlan-summary.md) on
[`SUNSTONE-H_B000.V002.P073`](firmware-sunstone-h-b000-v002-p073.md) with an SBH300, its meter an
[EnergyBridge](device-energybridge.md) with a SolaX AC-coupled on channel 2, where 13008, the load, leaves
channel 2 out and reads negative while the SolaX charges the battery. And
[adelin](installation-adelin.md)'s [SH6.0RS](../sources/sh60rs-b000v001p070-1p-adelin-anon-524876-battery-sungrow-winet-lan-summary.md) on
[`SUNSTONE-H_B000.V001.P070`](firmware-sunstone-h-b000-v001-p070.md) with three [SBS050](device-sbs-battery.md).

## What is established

- **The inverter's battery counters are off the battery's own**, by up to 10 % on discharge with one battery, and 13041 can
  also be a wrap out ([the comparison](../concepts/battery-energy-counters.md)).
- **Read on a direct link at one house**, icefest's over RS485: every component answered there, the
  battery firmware, sub-controller and history included, as on an SH-RT's cable.
- [31211](register-31211.md) answers 0x55; the forced-charging schedule and the discharge
  schedules answer with the SH-RT's layout.
- Version 1 reads `SUNSTONE-H_01011.03.68` on P068, `SUNSTONE-H_01011.03.66` on P066,
  `SUNSTONE-H_01011.02.67` and then `SUNSTONE-H_01011.02.69` on P067 -- it moved under an
  unchanged firmware string, see [P067](firmware-sunstone-h-b000-v002-p067.md) -- and
  `SUNSTONE-H_01011.02.65` on P065 and `SUNSTONE-H_01011.02.61` on P059: its own series, like the T's `PEARL-H_01011.01.45`
  (see [SH-T](device-sh-t.md)), never compared numerically with SH-RT's `.95.xx`.
- **Capability tests through the dongle**, beside icefest's over RS485. On P065 the PV cut did as it was told
  (3465 W, 0 W, 3092 W) and the stop was refused with an exception. On
  [P067](firmware-sunstone-h-b000-v002-p067.md) it did as well, at
  [bigz2012](installation-bigz2012.md)'s (3467 W, 0 W, 3641 W), with the forced charge and
  discharge acting beside it (1234 W and 1256 W against 1250 W). On P057 the restart took 4 s to
  stop and 291 s to run again; the forced checks moved the battery but the house moved more.
- **Neither start-power register answers on any SH-RS**: 33149 and 33150 are absent, which is
  what #743 concluded and what the P067 capability test states outright.
- [13074](register-13074.md) **stores a written word as handed** on P065, P057 and P066.
- **The PV cut is watched on P065, P066, P067, P070 and P073** ([bigz2012](../sources/sh10rs-b000v002p073-1p-bigz2012-anon-100029-battery-sungrow-winet-lan-summary.md); [adelin](../sources/sh60rs-b000v001p070-1p-adelin-anon-713131-battery-sungrow-winet-lan-summary.md)), and the site import limit (32998) on P066
  ([icefest](../sources/sh60rs-b000v001p066-1p-icefest-anon-857531-battery-sbr192-meter-direct-lan-2-summary.md))
  and P070 ([adelin](../sources/sh60rs-b000v001p070-1p-adelin-anon-524876-battery-sungrow-winet-lan-summary.md)), whose heartbeat (13080) was watched too.
- **The daily import counter (13036) may stand still.** On P070 it read 0 through a night in which the lifetime one rose
  5 kWh ([the reading](../sources/sh60rs-b000v001p070-1p-adelin-anon-524876-battery-sungrow-winet-lan-summary.md)). It reads 0 in every other SH-RS document as well except
  icefest's on P066, where it counts; one reading each, so 0 proves nothing there. The integration watches for it and
  then counts the day from the total (`src/sungrow_modbus/hybrid_inverter/grid_day.py`).
- **[Register 32998](register-32998.md) limits grid import**, at 0.01 kW, on Jam3s97's SH10RS by
  the owner's meter trace; the SH-RS diagnosed read 1300 (13.00 kW), but
  [icefest](installation-icefest.md)'s and [bigz2012](installation-bigz2012.md)'s read 1000 (10.00 kW).
- **13250 answers on every SH-RS read**, so the firmware strings are available here, against
  V1.1.16's remark that SH3.0-10RS does not support 13250-13369. The model table keeps
  `FIRMWARE_VERSIONS` in the RS family's absent set and the probe overrides it on every machine
  ([Maximo101](../sources/sh10rs-b000v002p067-1p-maximo101-anon-096514-battery-sungrow-direct-lan-summary.md)
  names the override; every SH-RS source page above reads the strings).
- **The SH8RS and SH10RS have four MPPTs**, and all four answer. The table excludes the RS family
  from `MPPT4`'s absent set for that reason but leaves it in `MPPT3`'s, which the probe then
  overrides. It costs nothing -- a probed capability survives the table -- and an SH3.0-6RS with
  two trackers is still right by the table.
- **A tracker that answers need not carry a string**, and the current says which. At
  [Maximo101](installation-maximo101.md)'s, `mppt4` reads 39.5 V to 53.6 V with **0.0 A** in every
  download, at 3.8 kW of PV and at 10.5 kW alike, while the other three account for
  `total_dc_power` to within 1 %
  ([that reading](../sources/sh10rs-b000v002p067-1p-maximo101-anon-096514-battery-sungrow-direct-lan-2-summary.md)).
  A floating input drifts above 50 V, which the
  [capability test](../concepts/capability-test.md)'s `mppt4 carries a string` check once took as
  evidence on its own; since 2026-11-19 it asks for the tracker's current with the voltage, which
  is what reads this machine right.
- **On P066 the forced-charging window cannot be written**: its days word, holding 33209,
  refuses with 0x04 over RS485 and through the dongle alike. A restart there: 2 s to stop,
  150-165 s to run.

## What Sungrow's datasheet adds

From the SH8.0/10RS datasheet V2 ([summary](../sources/sh-rt-v17-and-sh8-10rs-v2-datasheets-summary.md)), not measured here: 10000 W and 50 A for the battery each way, at 80 to 460 V. An
SBR224 works up to 511 V ([SBR manual](../sources/sbr064-256-user-manual-ver22-summary.md)), past that range, yet SH10RS
houses here run one ([brendan](installation-brendan.md), [bigz2012](installation-bigz2012.md)). Four trackers at 16 A,
starting at 50 V. The SH10RS is rated 9999 W; register 5001 reads 10000.

From the SH8.0/10RS manual Ver14 of 2024-05 ([summary](../sources/sh-rt-sh-t-sh-rs-user-manuals-summary.md)), not measured here either: above 560 V of PV the
battery neither charges nor discharges; an emergency charge, from 3 % under the minimum SoC to 1 % under it, ignores
every discharge command; at most three run in parallel. It lists the SBR096-192 and the SBH100-250, not the SBR224
those two houses run.
