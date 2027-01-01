---
type: entity
title: SAPPHIRE-H_B001.V000.P023
tags: [firmware, sapphire-h-b001-v000-p023]
created: '2026-10-29'
---

# SAPPHIRE-H_B001.V000.P023

SH-RT firmware in the B001 numbering ([SH-RT](device-sh-rt.md)), version strings `SAPPHIRE-H_01011.95.14`
and, at [peter-sm](installation-peter-sm.md) since an update, `.95.15` under the same package name. On `.95.15` holding 31248-31252 answer (1000, 750,
500, 250, 600), 65535 before: part of a [second voltage curve](register-31230-to-31252.md). Nothing else began to answer, and 13074 still multiplies
([twenty-eighth reading](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-26-summary.md)).
The most-measured firmware in the corpus.

- [Register 13074](register-13074.md) writes **times ten**, on SH10RT, SH10RT-20 and SH10RT-V112, cable and dongle.
- Forced charge, forced discharge and the export limit **act as commanded** on an SH10RT-V112,
  over the cable, all in one run at [peter-sm](installation-peter-sm.md).
- [Register 31211](register-31211.md) answers 0x55, and the cut is **confirmed** by a capability test
  on [fwitten](installation-fwitten.md)'s master: P023 is in `CONFIRMED_ON_FIRMWARE`.
- At [peter-sm](installation-peter-sm.md) the charge window's write of 33213 lost the connection
  in all fifteen runs that wrote it, where fwitten's window did as it was told;
  [open](../queries/does-writing-33213-drop-the-link-at-peter-sm.md).
- **Upper bounds, over the cable**: at [peter-sm](installation-peter-sm.md) (8100 W battery ceiling), 13059 refuses 51 % and
  13058 101 % with 0x04, while 33047, 33048 and 13052 store 8200 W and 33149 and 33150 store 1010 W
  ([sixteenth reading](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-14-summary.md)).
  On an original SH10RT with a 10000 W battery ceiling ([anonymous SH10RT](../sources/sh10rt-b001v000p023-3p-anonymous-anon-725337-battery-unknown-meter-direct-lan-summary.md)),
  13059 (51 %), 13058 (101 %) and **13052 (10100 W)** all refuse with 0x04, while 33047 and 33048 still store 10100 W and 33149 and 33150 store 1010 W.
  An SH10RT-20 with an SBR096 (4860 W ceiling) behaves like peter-sm's: 13058 refuses 101 % with 0x04, while 33047, 33048 and
  13052 store 4960 W and 33149 and 33150 store 1010 W ([bar12](../sources/sh10rt-20-b001v000p023-3p-bar12-anon-812576-battery-sbr096-meter-direct-lan-3-summary.md)).
- **[Register 5017](register-5017.md), total DC power, reads 0 W below about 100 W of PV** and on some polls up to about 200 W ([fwitten's pair at first light](../sources/witten-low-light-5017-2026-12-28-summary.md)); the integration shows the tracker sum for that 0. P020 and P022 report the same low power.
- **Register 13088 follows the export limit as a share of its maximum (5623)**, which on a 5 kW inverter is 6020 W ([mahagon](../sources/sh50rt-v112-b001v000p023-3p-mahagon-anon-111870-battery-sbr096-meter-direct-lan-2-summary.md)), over the cable: at
  [peter-sm](installation-peter-sm.md) (10000 W SH10RT-V112) with 13074 at 1250 W it read 12.5 %
  (92 % before the write;
  [sixteenth](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-14-summary.md),
  [eighteenth](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-16-summary.md)
  readings), and on an original SH10RT ([anonymous SH10RT](../sources/sh10rt-b001v000p023-3p-anonymous-anon-725337-battery-unknown-meter-direct-lan-summary.md))
  it read 12.5 % during 1250 W (100.0 % before).
- [Register 32998](register-32998.md), the site import limit, **holds under a forced charge**, over
  the cable and through a WiNet-S, at [bar12](installation-bar12.md); it does not cap the load with
  the battery empty ([the runs](../sources/bar12-import-limit-2026-11-07-summary.md)). It holds a
  scheduled charge too ([the schedule run](../sources/bar12-import-limit-schedule-2026-11-07-summary.md)).
  It held at peter-sm's SH10RT-V112 as well, but **not at [fwitten](installation-fwitten.md)'s cluster
  master**: a 1090 W cap left a 1250 W forced charge's 1718 W of import as it was
  ([the run](../sources/fwitten-import-limit-engine-2026-11-22-summary.md)), and four more, on either unit and both, changed
  nothing ([the cluster run](../sources/fwitten-import-limit-cluster-2026-11-24-summary.md)). **Nor at
  [ulfben](installation-ulfben.md)'s cluster master**: a 1330 W cap left ~1960 W of import under the same 1250 W
  charge, over the cable with nothing else polling ([the run](../sources/sh10rt-v112-b001v000p023-3p-ulfben-anon-357035-battery-sbr256-meter-direct-lan-summary.md)).
- **The discharge windows obey**: 958.5 W, 0 W, 993.5 W at [firetribe](installation-firetribe.md), with an SBR096
  ([second reading](../sources/sh60rt-v112-b001v000p023-3p-firetribe-anon-563360-battery-sbr096-meter-direct-lan-2-summary.md)).
- **[Register 13080](register-13080.md), the External EMS heartbeat, ends a charge by itself**: 40 written, a 1250 W
  charge over 40 to 42 s later ([the check](../sources/bar12-ems-heartbeat-2026-12-18-summary.md)).
- [Register 13017](register-13017.md) is a **switch**: `0xAA` wakes a low-SoC standby inverter and
  keeps it running, `0x55` returns it to Standby, any other word is refused
  ([the run](../sources/bar12-forced-startup-2026-11-07-summary.md)). A forced charge, EMS or
  scheduled, wakes it by itself in ~2 min.

- On an SH6.0RT-V112 ([firetribe](installation-firetribe.md)) 13074 writes **10 W per count**, read back: word 60
  gave 600 W, where 0.1 % of 6000 W would give 360 ([second reading](../sources/sh60rt-v112-b001v000p023-3p-firetribe-anon-563360-battery-sbr096-meter-direct-lan-2-summary.md)).
- On a 5 kW SH5.0RT-V112 with version 1 `.95.14` ([mahagon](installation-mahagon.md)) the probe of
  13074 was refused three times, and 600 W read back as 600: ten watts per count, as on every other size ([second reading](../sources/sh50rt-v112-b001v000p023-3p-mahagon-anon-111870-battery-sbr096-meter-direct-lan-2-summary.md)).

- **What a watched write confirmed on `.95.14` is offered on `.95.15` too**, because the gates know both as P023
  ([firmware gating](../concepts/firmware-gating.md)). On `.95.15` forced charge and discharge, the
  export limit, the site import limit and the EMS heartbeat have been watched since ([peter-sm](../sources/sh10rt-v112-b001v000p023-3p-anonymous-anon-914778-battery-sbr160-meter-direct-lan-3-summary.md)); the PV cut has not.

- **[The clock](register-5000-to-5005.md) can be set**: a minute ahead in one write, 59 s read back and running on 12 s, at [bar12](installation-bar12.md) over the cable ([the run](../sources/sh10rt-20-b001v000p023-3p-bar12-anon-812576-battery-sbr096-meter-direct-lan-3-summary.md)), so P023 is in `CONFIRMED_ON_FIRMWARE` for `CLOCK_CONTROL`. Through a WiNet-S as well, on 95.14 at [an SH8.0RT-20](../sources/sh80rt-20-3p-anonymous-anon-733159-battery-sungrow-direct-lan-2-summary.md).- **The EV charger block drives a car**: at [Josch](installation-josch.md) it followed the user current (33545), a stop and a start (33540), in
  user-defined mode, through a WiNet-S ([the diagnosis](../sources/sh60rt-v112-b001v000p023-3p-josch-anon-120547-battery-sbr096-winet-lan-summary.md)), so P023 is in `CONFIRMED_ON_FIRMWARE` for
  `EV_CHARGER_CONTROL`. Not for the window (33546-33549), which nobody wrote here.

## Diagnoses

- [SH6.0RT-V112, B001.V000.P023, Josch, an AC011E-01 charging a car behind a WiNet-S](../sources/sh60rt-v112-b001v000p023-3p-josch-anon-120547-battery-sbr096-winet-lan-summary.md)
- [sh10rt-20-b001v000p023-3p-bar12-anon-812576-battery-sbr096-meter-direct-lan-3](../sources/sh10rt-20-b001v000p023-3p-bar12-anon-812576-battery-sbr096-meter-direct-lan-3-summary.md), 2026-12-31, 1.1.0b1, the clock
- [SH5.0RT-V112, B001.V000.P023, mahagon, the inverter's own LAN port](../sources/sh50rt-v112-b001v000p023-3p-mahagon-anon-111870-battery-sbr096-meter-direct-lan-summary.md)
- [SH5.0RT-V112, B001.V000.P023, mahagon, the inverter's own LAN port, second reading](../sources/sh50rt-v112-b001v000p023-3p-mahagon-anon-111870-battery-sbr096-meter-direct-lan-2-summary.md)
- [SH10RT-V112, B001.V000.P023, anonymous, the inverter's own LAN port, thirty-first reading](../sources/sh10rt-v112-b001v000p023-3p-anonymous-anon-914778-battery-sbr160-meter-direct-lan-3-summary.md)
- [SH5.0RT-V112, B001.V000.P023, mahagon, a WiNet-S2 on WiFi](../sources/sh50rt-v112-b001v000p023-3p-mahagon-anon-111870-battery-sbr096-winet-wlan-summary.md)
- [SH6.0RT-V112, B001.V000.P023, firetribe, the inverter's own LAN port](../sources/sh60rt-v112-b001v000p023-3p-firetribe-anon-563360-battery-sbr096-meter-direct-lan-summary.md)
- [SH6.0RT-V112, B001.V000.P023, firetribe, through a Modbus proxy, second cable reading](../sources/sh60rt-v112-b001v000p023-3p-firetribe-anon-563360-battery-sbr096-meter-direct-lan-2-summary.md)
- [SH6.0RT-V112, B001.V000.P023, firetribe, a WiNet-S on Ethernet](../sources/sh60rt-v112-b001v000p023-3p-firetribe-anon-563360-battery-sbr096-winet-lan-summary.md)
- [SH10RT-20, B001.V000.P023, bar12, the inverter's own LAN port](../sources/sh10rt-20-b001v000p023-3p-bar12-anon-812576-battery-sbr096-meter-direct-lan-summary.md)
- [SH10RT-20, B001.V000.P023, bar12, a WiNet-S on WiFi](../sources/sh10rt-20-b001v000p023-3p-bar12-anon-812576-battery-sbr096-winet-wlan-summary.md)
- [SH10RT-20, B001.V000.P023, sisu70, the inverter's own LAN port](../sources/sh10rt-20-b001v000p023-3p-sisu70-anon-201014-battery-sbr128-meter-direct-lan-summary.md)
- [SH10RT-20, B001.V000.P023, sisu70, a WiNet-S on Ethernet](../sources/sh10rt-20-b001v000p023-3p-sisu70-anon-201014-battery-sbr128-winet-lan-summary.md)
- [SH10RT-20, B001.V000.P023, sisu70, a WiNet-S on WiFi](../sources/sh10rt-20-b001v000p023-3p-sisu70-anon-201014-battery-sbr128-winet-wlan-summary.md)
- [SH10RT-V112, B001.V000.P023, anonymous, the inverter's own LAN port](../sources/sh10rt-v112-b001v000p023-3p-anonymous-anon-914778-battery-sbr160-meter-direct-lan-summary.md)
- [SH10RT-V112, B001.V000.P023, peter_sm, the inverter's own LAN port](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-summary.md)
- [SH10RT-V112, B001.V000.P023, peter_sm, the inverter's own LAN port, third reading](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-2-summary.md)
- [SH10RT-V112, B001.V000.P023, fwitten slave, the inverter's own LAN port](../sources/sh10rt-v112-b001v000p023-3p-fwitten-anon-334424-battery-none-direct-lan-summary.md)
- [SH10RT-V112, B001.V000.P023, fwitten slave, a WiNet-S (medium not reported)](../sources/sh10rt-v112-b001v000p023-3p-fwitten-anon-334424-battery-none-winet-summary.md)
- [SH10RT-V112, B001.V000.P023, fwitten master, the inverter's own LAN port](../sources/sh10rt-v112-b001v000p023-3p-fwitten-anon-864931-battery-sbr096-meter-direct-lan-summary.md)
- [SH10RT-V112, B001.V000.P023, fwitten master, a WiNet-S (medium not reported)](../sources/sh10rt-v112-b001v000p023-3p-fwitten-anon-864931-battery-sbr096-winet-summary.md)
- [SH10RT-V112, B001.V000.P023, peter_sm, the inverter's own LAN port, fourth reading](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-3-summary.md)
- [SH10RT-V112, B001.V000.P023, peter_sm, the inverter's own LAN port, fifth reading](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-4-summary.md)
- [SH10RT-V112, B001.V000.P023, peter_sm, the inverter's own LAN port, sixth reading](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-5-summary.md)
- [SH10RT-V112, B001.V000.P023, peter_sm, the inverter's own LAN port, seventh reading](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-6-summary.md)
- [SH10RT-V112, B001.V000.P023, peter_sm, the inverter's own LAN port, eighth reading, a diagnostics download](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-7-summary.md)
- [SH10RT-V112, B001.V000.P023, peter_sm, the inverter's own LAN port, ninth reading, a diagnostics download](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-8-summary.md)
- [SH10RT-V112, B001.V000.P023, peter_sm, the inverter's own LAN port, eleventh reading](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-9-summary.md)
- [SH10RT-V112, B001.V000.P023, peter_sm, the inverter's own LAN port, twelfth reading](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-10-summary.md)
- [SH10RT-V112, B001.V000.P023, peter_sm, the inverter's own LAN port, thirteenth reading](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-11-summary.md)
- [SH10RT-V112, B001.V000.P023, peter_sm, the inverter's own LAN port, fourteenth reading](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-12-summary.md)
- [SH10RT-V112, B001.V000.P023, peter_sm, the inverter's own LAN port, fifteenth reading](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-13-summary.md)
- [SH6.0RT-20, B001.V000.P023, anonymous, through a Modbus proxy, SBR064, second reading](../sources/sh60rt-20-b001v000p023-3p-anonymous-anon-430531-battery-sbr064-meter-direct-lan-2-summary.md)
- [SH10RT-V112, B001.V000.P023, peter_sm, the inverter's own LAN port, tenth reading, with a capability test](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-thirdparty-meter-direct-lan-summary.md)
- [SH10RT-V112, B001.V000.P023, anonymous, the inverter's own LAN port, SBR224](../sources/sh10rt-v112-b001v000p023-3p-anonymous-anon-403155-battery-sbr224-meter-direct-lan-summary.md)
- [SH6.0RT-20, B001.V000.P023, anonymous, through a Modbus proxy, SBR064](../sources/sh60rt-20-b001v000p023-3p-anonymous-anon-430531-battery-sbr064-meter-direct-lan-summary.md)
- [SH10RT-V112, B001.V000.P023, peter_sm, the inverter's own LAN port, sixteenth reading](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-14-summary.md)
- [SH10RT-V112, B001.V000.P023, peter_sm, the inverter's own LAN port, seventeenth reading](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-15-summary.md)
- [SH10RT-V112, B001.V000.P023, peter_sm, the inverter's own LAN port, eighteenth reading](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-16-summary.md)
- [SH10RT-V112, B001.V000.P023, peter_sm, the inverter's own LAN port, nineteenth reading](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-17-summary.md)
- [SH10RT-V112, B001.V000.P023, peter_sm, the inverter's own LAN port, twentieth reading](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-18-summary.md)
- [SH10RT-V112, B001.V000.P023, peter_sm, the inverter's own LAN port, twenty-first reading](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-19-summary.md)
- [SH10RT-V112, B001.V000.P023, peter_sm, the inverter's own LAN port, twenty-second reading](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-20-summary.md)
- [SH10RT-V112, B001.V000.P023, peter_sm, the inverter's own LAN port, twenty-third reading](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-21-summary.md)
- [SH10RT-V112, B001.V000.P023, peter_sm, the inverter's own LAN port, twenty-fourth reading](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-22-summary.md)
- [SH10RT-V112, B001.V000.P023, peter_sm, the inverter's own LAN port, twenty-fifth reading](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-23-summary.md)
- [SH10RT-V112, B001.V000.P023, peter_sm, the inverter's own LAN port, twenty-sixth reading](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-24-summary.md)
- [SH10RT-V112, B001.V000.P023, peter_sm, the inverter's own LAN port, twenty-seventh reading](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-25-summary.md)
- [SH10RT-V112, B001.V000.P023, peter_sm, the inverter's own LAN port, twenty-eighth reading, after a firmware update](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-26-summary.md)
- [SH10RT-20, B001.V000.P023, bar12, the inverter's own LAN port, second reading](../sources/sh10rt-20-b001v000p023-3p-bar12-anon-812576-battery-sbr096-meter-direct-lan-2-summary.md)
- [SH10RT-20, B001.V000.P023, bar12, a WiNet-S on WiFi, second reading](../sources/sh10rt-20-b001v000p023-3p-bar12-anon-812576-battery-sbr096-winet-wlan-2-summary.md)
- [SH10RT-20, B001.V000.P023, bar12, a WiNet-S over TLS 516, third reading](../sources/sh10rt-20-b001v000p023-3p-bar12-anon-812576-battery-sbr096-winet-wlan-3-summary.md)
- [SH10RT-V112, B001.V000.P023, fwitten master, the inverter's own LAN port, second reading](../sources/sh10rt-v112-b001v000p023-3p-fwitten-anon-864931-battery-sbr096-meter-direct-lan-2-summary.md)
- [SH6.0RT-V112, B001.V000.P023, firetribe, third cable reading](../sources/sh60rt-v112-b001v000p023-3p-firetribe-anon-563360-battery-sbr096-meter-direct-lan-3-summary.md)
- [SH8.0RT-V112, B001.V000.P023, tristangrichard, the inverter's own LAN port](../sources/sh80rt-v112-b001v000p023-3p-tristangrichard-anon-044771-battery-sbr096-meter-direct-lan-summary.md)
- [SH10RT-V112, B001.V000.P023, anonymous, through a Modbus proxy under load, SBR128](../sources/sh10rt-v112-b001v000p023-3p-anonymous-anon-334551-battery-sbr128-meter-direct-lan-summary.md)
- [SH10RT-V112, B001.V000.P023, anonymous, through a WiNet-S, with an AC011E-01 at unit 4](../sources/sh10rt-v112-b001v000p023-3p-anonymous-anon-140762-battery-unknown-winet-summary.md)
- [SH10RT, B001.V000.P023, anonymous, the inverter's own LAN port, with capability test](../sources/sh10rt-b001v000p023-3p-anonymous-anon-725337-battery-unknown-meter-direct-lan-summary.md)
- [SH8.0RT-20 on 01011.95.14, anonymous, a WiNet-S that forwards little, 13 test runs](../sources/sh80rt-20-3p-anonymous-anon-733159-battery-sungrow-direct-lan-summary.md)
- [the same SH8.0RT-20, second reading, the clock set through the WiNet-S](../sources/sh80rt-20-3p-anonymous-anon-733159-battery-sungrow-direct-lan-2-summary.md)
- [SH10RT-20, B001.V000.P023, anonymous, through a WiNet-S, under an external EMS](../sources/sh10rt-20-b001v000p023-3p-anonymous-anon-819738-battery-unknown-module-summary.md)
- [SH10RT-V112, B001.V000.P023, ulfben, cluster master over the cable](../sources/sh10rt-v112-b001v000p023-3p-ulfben-anon-357035-battery-sbr256-meter-direct-lan-summary.md)
