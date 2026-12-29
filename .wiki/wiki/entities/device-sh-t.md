---
type: entity
title: SH-T hybrid inverters
tags: [inverter, sh-t, pearl-h, three-phase]
created: '2026-10-29'
---

# SH-T hybrid inverters

The larger three-phase hybrids: SH10T (`0x0E23`), SH15T, SH20T and SH25T in this corpus, on firmware
family `PEARL-H`: [`P069`](firmware-pearl-h-b000-v000-p069.md), [`P071`](firmware-pearl-h-b000-v000-p071.md) and [`P073`](firmware-pearl-h-b000-v000-p073.md) through a WiNet-S,
[`P067`](firmware-pearl-h-b000-v000-p067.md) through a [Logger](device-logger.md) and a WiNet-S2, and
[`B001.V001.P038`](firmware-pearl-h-b001-v001-p038.md) and [`B001.V001.P041`](firmware-pearl-h-b001-v001-p041.md)
on an SH10T through a WiNet-S2. They pair
with the [SBH](device-sbh-battery.md) high-voltage battery, and with an
[SBR](device-sbr-battery.md) at FullHD23, code-imstillalive and an
[anonymous SH20T](../sources/sh20t-b000v000p073-3p-anonymous-anon-502300-battery-sungrow-module-summary.md).

## What is established

- **Read twice without a module, over RS485**: [oliver-graf](installation-oliver-graf.md)'s SH25T on P071
  ([the reading](../sources/sh25t-b000v000p071-3p-oliver-graf-anon-112917-battery-sbh400-meter-direct-lan-summary.md)),
  and an anonymous SH15T on [PEARL-H 01011.01.30](firmware-pearl-h-01011-01-30.md) through a Modbus server, whose
  firmware block (13250-13280) and meter channel 2 (13200) drop the connection, as on the old SH-RT versions; with two
  capability-test runs ([the reading](../sources/sh15t-3p-anonymous-anon-150953-battery-sbh100-meter-direct-lan-summary.md)).
  Updated to P073 two days later, the same machine answers all of them
  ([the reading](../sources/sh15t-b000v000p073-3p-anonymous-anon-150953-battery-sbh100-meter-direct-lan-summary.md)).
  Every other reading went through a [WiNet-S](device-winet-s.md) or, two at
  [code-imstillalive](installation-code-imstillalive.md), a Logger1000A, which refused the same blocks a WiNet-S does. There
  is no third way in: **the T series has no LAN port of its own**, only a WiNet-S2 (the one module
  Sungrow lists for it, [the manual](../sources/winet-s-s2-user-manual-ver12-summary.md)) or an RS485
  adapter, by ra1k-0's owner (issue #772), s-hamann's and Gnarfoz citing Sungrow's SH5-25T manual
  ([the posts](../sources/github-786-808-2026-12-14-to-16-summary.md)).
- **What the T lacks, by that reading**: the battery start thresholds (33149, 33150) and the energy history (6100,
  6227-6637) answer `0xFFFF`. Its running state `0x8100` is its own word, not a dongle's.
- **The inverter's battery counters are a few percent off the battery's own**, in both directions, at oliver-graf to 102 %
  discharged of charged. The battery's pair is the plausible one ([the comparison](../concepts/battery-energy-counters.md)).
- **31211 answers 0x55** on P069, P071, P073, P067, P038 and P041, as on SH-RT P022/P023, and **the PV cut acts** on P071, P067, P069 (7580 W, 30 W, 7411 W at [jusmop](installation-jusmop.md)), P073 (1838 W, 1 W, 1133 W) and P038 (below):
  20421 W, 28 W, 20395 W at [ra1k-0](installation-ra1k-0.md) on P071 and 1828 W, 2 W, 1762 W at
  [Mike Grant](installation-mike-grant.md) on P067, each through a WiNet-S; see
  [register 31211](register-31211.md). The T also has 13018, which is unwritten.
- **A second capability test at oliver-graf, in sunshine with the battery at 60 %** ([the run](../sources/sh25t-b000v000p071-3p-oliver-graf-anon-112917-battery-sbh400-meter-rs485-summary.md)): the forced
  charge and discharge followed at once (1249.5 W and 1249 W for 1250 W), export fell from 9740 W to 1253 W under a
  1250 W cap (not judged, PV moved), 13088 took a ratio and 13074 followed, and the global MPP scan swept a tracker.
- **The first capability test on P073**, through a WiNet-S2 ([the run](../sources/sh15t-b000v000p073-3p-anonymous-anon-400533-battery-sbh200-winet-lan-summary.md)): the PV cut and the global MPP scan act;
  the [EMS heartbeat](register-13080.md) did not end a charge within 66 s.
- **The second on P073, over RS485** ([the run](../sources/sh15t-b000v000p073-3p-anonymous-anon-150953-battery-sbh100-meter-direct-lan-summary.md)):
  the heartbeat ended a charge after 37 to 40 s, the site import limit held, and the feed-in ratio stored as handed
  with 13074 following; P073 is in `CONFIRMED_ON_FIRMWARE` for the heartbeat and the import limit.
- **One capability test without a dongle**, at [oliver-graf](installation-oliver-graf.md) on P071 ([the run](../sources/sh25t-b000v000p071-3p-oliver-graf-anon-112917-battery-sbh400-meter-direct-lan-2-summary.md)): 13058, 13059, 13074,
  13100, 13052, 33047 and 33048 stored what they were given, the PV cut acts, and [33209](register-33209.md) refuses. A forced charge did not start
  within 28 s from a discharging battery ([13052](register-13052.md)).
- **Four capability tests through a WiNet-S**, two at [ra1k-0](installation-ra1k-0.md) and two at
  [GalKar](installation-galkar.md), so only their behavioural legs are
  evidence: the forced discharge did as it was told (1252 W and 1245.5 W for 1250 W), and so did
  the forced charge (1248 W for 1250 W) and the PV cut, at both. Three restarts: stopped in 2 s, running
  145 s and 181 s (GalKar) and 147.5 s (ra1k-0) after the start command. Its readbacks matched the specification except [13074](register-13074.md), which
  P071 stores as handed ([GalKar](../sources/sh15t-b000v000p071-3p-galkar-anon-301953-battery-sbh150-winet-lan-2-summary.md)). Everything else about writes on this family is
  carried over from SH-RT, not measured.
- **The first SH10T capability test**, on [P041](firmware-pearl-h-b001-v001-p041.md) at
  [Omar](installation-omar.md), through a WiNet-S2 behind a proxy ([the diagnosis](../sources/sh10t-b001v001p041-3p-omar-anon-609050-battery-sbh100-direct-lan-summary.md)): two runs at 5-14 %, both
  outcome 5. The battery's live ceiling is **enforced** on [33047, 33048](register-33047-and-33048.md) and
  [13052](register-13052.md), where SH-RT P022/P023 store a step over it, so a house value above it (15000 W) cannot
  be written back; 13074 stores as handed by the no-op probe; the forced charge, 33209 and EMS modes 0 and 2 were
  refused with 0x04 through a dongle that refused reads too.
- **The first P067 capability test**, at [Mike Grant](installation-mike-grant.md), an SH15T through a WiNet-S2
  ([the diagnosis](../sources/sh15t-b000v000p067-3p-mike-grant-anon-880830-battery-sbh200-winet-lan-summary.md)): 31 runs over three days, the first outcome 5, the rest outcome 3. The forced charge and
  discharge, the PV cut, the discharge windows and a restart (stopped in 2.0 s, running 142.5 s after the start) did
  as they were told. Unlike P041, writes 100 W above the battery's live ceiling to
  [33047, 33048](register-33047-and-33048.md) and [13052](register-13052.md) were **taken**; a house value of
  30000 W on 33047 was refused, which made the first run's outcome 5. 13074 stores as handed by the no-op probe;
  [33209](register-33209.md) refused every write, though a forced-charging window set in iSolarCloud there reads
  back in 33208-33214 ([the reading](../sources/sh15t-b000v000p067-3p-mike-grant-anon-880830-battery-sbh200-winet-lan-2-summary.md)).
- **Later P067 runs** at the same house, on 0.1.68: the [site import limit](register-32998.md) held, the second SH-T
  firmware after P038; and a forced discharge read 0 W with the battery at its
  [backup reserve](register-13100.md) ([the reading](../sources/sh15t-b000v000p067-3p-mike-grant-anon-880830-battery-sbh200-winet-lan-5-summary.md)).
- **The first P038 capability test**, at [BiergitKraft](installation-biergitkraft.md), an SH10T through a WiNet-S2
  ([the diagnosis](../sources/sh10t-b001v001p038-3p-biergitkraft-anon-384313-battery-sbh100-winet-lan-2-summary.md)): 40 runs from 2026-11-21 to 2026-12-03, every setting restored. The PV cut,
  forced startup at a low battery, the [site import limit](register-32998.md), the forced charge and the discharge
  windows did as they were told, so P038 is the first B001 T with confirmed controls. 13059, 13058, 33047, 33048
  and 13052 refused a step over their bounds with 0x04; [33209](register-33209.md) refused every write. 13074's
  write scale is unmeasured: the house holds 0 W.
- **Through an [iHomeManager](device-ihomemanager.md)** an SH15T answered with no identity (5000 0xFFFF, no
  firmware) and zeros at night, but its rating, capacity and pack right; one anonymous 0.1.0a43 reading
  ([the diagnosis](../sources/unknown-1p-anonymous-anon-223557-battery-sbh150-direct-lan-summary.md)).

## The export counters are the map's

Total export (13046-13047) and total output (5004-5005) are separate counters, and the daily export (13045) counts:
[Mike Grant](../sources/sh15t-b000v000p067-3p-mike-grant-anon-880830-battery-sbh200-winet-lan-4-summary.md) read 46.2 kWh
exported of 316.7, 0.8 that day, and the
[anonymous SH20T](../sources/sh20t-b000v000p071-3p-anonymous-anon-313924-battery-sbh100-winet-lan-summary.md) on P071 27.2 of
181.2, 0.1 that day. Two readings on P071 show the two totals **equal**, with 0 that day:
[ra1k-0](../sources/sh20t-b000v000p071-3p-ra1k-0-anon-941258-battery-sbh400-winet-wlan-summary.md) (19030.6 kWh, exporting
8.5 kW) and [jm493](../sources/sh15t-b000v000p071-3p-jm493-anon-005782-battery-sbh200-winet-lan-summary.md) (31727.7 kWh).
Both came through WiNet-S firmware P032, the others on P071 through P033: a hint at the dongle, not a measurement.
**On P069 through a WiNet-S `P032` the daily registers were watched stand still**: at [jusmop](installation-jusmop.md),
daily export (13045) read 0 while total export (13046-13047) rose 1 kWh five times in an afternoon, and daily import
(13036) read 0 too, while export *from PV* (13005) kept up with its total
([the diagnosis](../sources/sh15t-b000v000p069-3p-jusmop-anon-401780-battery-sbr224-winet-wlan-summary.md)). The totals are right, so the integration counts the day from them once a daily register is seen falling behind
(`src/sungrow_modbus/hybrid_inverter/grid_day.py`); the diagnosis keeps reading the registers themselves.
A daily register can also run **ahead** of its total: on [tobi's SH15T](installation-tobi.md) (P073, WiNet-S2, a proxy in
between) the owner saw daily export rise from 0 to 1.7 kWh overnight, about 0.1 every 40 min, while total export stood
still, then stand while the total rose 1.4 kWh (issue #832, integration 1.0.12; reported, no recording here). `grid_day.py`
gives such a lead no credit, so it takes over once 1 kWh was exported without the register, and stays.
**On P073 at [Tobi](installation-tobi.md) daily import counts short**: it stood at 0, 1.8 and 1.9 kWh while its total rose
1 kWh each time, through a WiNet-S2 and a proxy, with daily export keeping up ([the diagnosis](../sources/sh15t-b000v000p073-3p-tobi-anon-386851-battery-sbh100-winet-lan-summary.md)). So a register that
leaves 0 has not made up what it missed, and the integration goes on counting from the total until a day in which the
register kept up.
ra1k-0's later readings, under an iHomeManager (13050 = 3), read 0 in every export register, and so does
[an anonymous SH20T on P073](../sources/sh20t-b000v000p073-3p-anonymous-anon-502300-battery-sungrow-module-summary.md) under one, where export *from PV* still counts (27.1 kWh that day, 400.4 in all).

## Version strings are their own series

Version 1 on the T reads `PEARL-H_01011.01.45` (ra1k-0 and jm493), and `PEARL-H_01011.01.42` on
the SH10T at [BiergitKraft](installation-biergitkraft.md), where every
SH-RT reads `SAPPHIRE-H_01011.95.xx`. The platform is part of the string and
the numbering restarts with it, so `.01.45` is not older than `.95.03`.
Anything gated on Version 1 matches the whole string, platform included, and
never compares the numeric tail across platforms.

## Diagnoses

[BiergitKraft](installation-biergitkraft.md) and [Omar](installation-omar.md) (SH10T, a WiNet-S2), [fullhd23](installation-fullhd23.md), [GalKar](installation-galkar.md),
[jm493](installation-jm493.md), [Mike Grant](installation-mike-grant.md) and [ra1k-0](installation-ra1k-0.md), and
[an anonymous SH20T](../sources/sh20t-b000v000p071-3p-anonymous-anon-313924-battery-sbh100-winet-lan-summary.md) and
[another on P073](../sources/sh20t-b000v000p073-3p-anonymous-anon-502300-battery-sungrow-module-summary.md), [WS](installation-ws.md), an SH25T on P073 under an iHomeManager, [jusmop](installation-jusmop.md), an SH15T on P069, [Adam Grieger](installation-adam-grieger.md), an SH25T on P071, and [brucesm](installation-brucesm.md), an SH15T on [PEARL-H 01011.01.31](firmware-pearl-h-01011-01-31.md), all through a WiNet-S;
[oliver-graf](installation-oliver-graf.md), an SH25T over RS485; [code-imstillalive](installation-code-imstillalive.md), an SH25T and an SH15T through a Logger; an anonymous SH15T
through an iHomeManager ([the diagnosis](../sources/unknown-1p-anonymous-anon-223557-battery-sbh150-direct-lan-summary.md)).

## What Sungrow's manual adds

From the manual Ver17 of 2025-04 ([summary](../sources/sh-rt-sh-t-sh-rs-user-manuals-summary.md)), not measured here:

- **The battery charges at up to 15000 W on an SH5T to SH12T and 30000 W on an SH15T to SH25T**, above the AC rating, and
  discharges at the AC rating; 50 A each way. 33047 held exactly those charge figures at
  [Omar](installation-omar.md)'s SH10T and [Mike Grant](installation-mike-grant.md)'s SH15T
  ([registers 33047 and 33048](register-33047-and-33048.md)).
- Above 950 V of PV the battery neither charges nor discharges.
- An emergency charge, from 3 % under the minimum SoC to 1 % under it, ignores every discharge command.
- Up to four of one type in parallel. Two DO relays, the second for a generator.
- The network comes from the WiNet-S2; the RJ45 sockets are for the meter and the battery.
