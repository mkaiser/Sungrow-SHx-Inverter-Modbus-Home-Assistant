---
type: entity
title: Register 31211 (PV generation cut)
tags: [register, holding, pv-cut, firmware-gated, undocumented]
created: '2026-10-29'
---

# Register 31211 (PV generation cut)

Holding register 31211 stops PV production when written `0xAA`, and `0x55`
lets PV run again. **It is not in Sungrow's protocol document**: it was found
by watching what iSolarCloud writes.

## Where it answers

By the committed register dumps (asserted in `tests/test_pv_generation_cut.py`):

| Inverter firmware (13250) | 31211 |
| --- | --- |
| [B001.V000.P020](firmware-sapphire-h-b001-v000-p020.md) | 0xFFFF |
| [B001.V000.P019](firmware-sapphire-h-b001-v000-p019.md) | its unavailable value, by the decoded readings of [one diagnosis](../sources/sh10rt-b001v000p019-3p-st-anon-824353-battery-unknown-meter-direct-lan-summary.md) without a register dump |
| 13250 refused, 2582 = [01011.95.03](firmware-sapphire-h-01011-95-03.md) | 0xFFFF |
| [B001.V000.P022](firmware-sapphire-h-b001-v000-p022.md) | 0x55 |
| [B001.V000.P023](firmware-sapphire-h-b001-v000-p023.md) | 0x55 |
| [PEARL-H_B000.V000.P067](firmware-pearl-h-b000-v000-p067.md) | 0x55 |
| [PEARL-H_B000.V000.P071](firmware-pearl-h-b000-v000-p071.md) | 0x55 |
| [PEARL-H 01011.01.31](firmware-pearl-h-01011-01-31.md) | 0x55; one cut at 734 W of PV did nothing, through a WiNet-S ([brucesm](installation-brucesm.md), [the reading](../sources/sh15t-3p-brucesm-anon-307672-battery-sbh400-winet-wlan-summary.md)) |
| [PEARL-H_B001.V001.P038](firmware-pearl-h-b001-v001-p038.md) | 0x55 |
| [PEARL-H_B001.V001.P041](firmware-pearl-h-b001-v001-p041.md) | 0x55 |
| [SUNSTONE-H_B000.V001.P070](firmware-sunstone-h-b000-v001-p070.md) | 0x55 |
| [SUNSTONE-H_B000.V001.P068](firmware-sunstone-h-b000-v001-p068.md) | 0x55 |
| [SUNSTONE-H_B000.V001.P066](firmware-sunstone-h-b000-v001-p066.md) | 0x55 |
| [SUNSTONE-H_B000.V002.P065](firmware-sunstone-h-b000-v002-p065.md) | 0x55 |
| [PEARL-H_B000.V000.P073](firmware-pearl-h-b000-v000-p073.md) | 0x55; the cut confirmed, 1838 W, 1 W, 1133 W through a WiNet-S2 ([an anonymous SH15T](../sources/sh15t-b000v000p073-3p-anonymous-anon-400533-battery-sbh200-winet-lan-summary.md)); 910 W, 1 W, 772 W ([Tobi](../sources/sh15t-b000v000p073-3p-tobi-anon-386851-battery-sbh100-winet-lan-summary.md)) |
| [PEARL-H_B000.V000.P069](firmware-pearl-h-b000-v000-p069.md) | 0x55; the cut confirmed, 7580 W, 30 W, 7411 W through a WiNet-S ([jusmop](installation-jusmop.md)) |
| [SUNSTONE-H_B000.V002.P067](firmware-sunstone-h-b000-v002-p067.md) | 0x55 |
| [SUNSTONE-H_B000.V002.P073](firmware-sunstone-h-b000-v002-p073.md) | 0x55; the cut confirmed, 10046 W, 68.5 W, 10027 W through a WiNet-S2 ([bigz2012](../sources/sh10rs-b000v002p073-1p-bigz2012-anon-100029-battery-sungrow-winet-lan-summary.md)) |
| [SUNSTONE-H_B000.V002.P059](firmware-sunstone-h-b000-v002-p059.md) | 0x55 |
| [SUNSTONE-H_B000.V002.P057](firmware-sunstone-h-b000-v002-p057.md) | 0x55 (read in `readings`; the document has no dump) |

The same two inverters at [fwitten](installation-fwitten.md) answer the
sentinel on 95.03 and 0x55 on P023, so the firmware decides. The string that
decides is 13250, not 2582.

## In the integration

| What the device shows | Entity |
| --- | --- |
| 0xFFFF, 0, or anything but 0x55/0xAA | none |
| 0x55 or 0xAA | binary sensor **PV generation cut** |
| ...and its firmware is in `CONFIRMED_ON_FIRMWARE` | switch **Cut PV generation** |

`CONFIRMED_ON_FIRMWARE` holds P022 and P023 on the SH-RT, each confirmed by a capability test
over the inverter's own LAN port: P023 on fwitten's master (1213 W, 0 W,
1199 W), P022 on [gerd's](installation-gerd.md) SH8.0RT-V112 (2938 W, 0 W,
1913 W; [the diagnosis](../sources/sh80rt-v112-b001v000p022-3p-gerd-anon-002678-battery-sbr096-meter-direct-lan-summary.md)).
P023 again on [firetribe](installation-firetribe.md)'s SH6.0RT-V112 (1121 W, 0 W, 1119 W; [the diagnosis](../sources/sh60rt-v112-b001v000p023-3p-firetribe-anon-563360-battery-sbr096-meter-direct-lan-2-summary.md)).
It also holds the SH-RS's P065, confirmed through a WiNet-S at
[Jam3s97](installation-jam3s97.md)'s (3465 W, 0 W, 3092 W): the dongle forwards the write, and
the behaviour is the evidence a dongle cannot spoil. **And the SH-RS's P067**, confirmed the same
way at [bigz2012](installation-bigz2012.md)'s through a WiNet-S2 (3467 W, 0 W, 3641 W;
[the diagnosis](../sources/sh10rs-b000v002p067-1p-bigz2012-anon-100029-battery-sungrow-winet-lan-summary.md)),
where the owner ran the test in daylight with the restart left out. **And the SH-RS's P066**, over
RS485 through a Waveshare converter at [icefest](installation-icefest.md)'s (811 W, 0 W, 576 W;
[the diagnosis](../sources/sh60rs-b000v001p066-1p-icefest-anon-857531-battery-sbr192-meter-direct-lan-2-summary.md)). And the SH-T's P071, through a
dongle again at [ra1k-0](installation-ra1k-0.md)'s SH20T (20421 W, 28 W, 20395 W;
[the diagnosis](../sources/sh20t-b000v000p071-3p-ra1k-0-anon-941258-battery-sbh400-winet-wlan-2-summary.md)). And the SH-T's P067, through a
WiNet-S2 at [Mike Grant](installation-mike-grant.md)'s SH15T (1828 W, 2 W, 1762 W; [the diagnosis](../sources/sh15t-b000v000p067-3p-mike-grant-anon-880830-battery-sbh200-winet-lan-summary.md)). And the SH-T's [P038](firmware-pearl-h-b001-v001-p038.md), through a WiNet-S2 at [BiergitKraft](installation-biergitkraft.md)'s SH10T (1344 W, 1 W, 1338 W; [the diagnosis](../sources/sh10t-b001v001p038-3p-biergitkraft-anon-384313-battery-sbh100-winet-lan-2-summary.md)). And the SH-RS's [P070](firmware-sunstone-h-b000-v001-p070.md), through a WiNet-S at [adelin](installation-adelin.md)'s SH6.0RS (976 W, 0 W, 819 W; [the diagnosis](../sources/sh60rs-b000v001p070-1p-adelin-anon-713131-battery-sungrow-winet-lan-summary.md)). The cut stops all PV, whatever the house draws. See [firmware gating](../concepts/firmware-gating.md).

P071 again, without a module, on [oliver-graf](installation-oliver-graf.md)'s SH25T (2274 W, 0 W, 2396.5 W;
[the diagnosis](../sources/sh25t-b000v000p071-3p-oliver-graf-anon-112917-battery-sbh400-meter-direct-lan-2-summary.md)).

**The cut is a ramp.** After `0xAA`, DC power holds for about 6 s and reaches
0 W about 20 s after the write. After `0x55` it returns about 8 s later and is
full within about 20 s. `PV_CUT_SETTLE` (35 s) waits out the ramp.

Whether it works on P022 and P071 is [answered: yes on both](../queries/does-the-pv-cut-work-on-p022-and-p071.md).
What is still open is T-034 (PV cut beyond four).
