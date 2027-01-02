---
type: entity
title: PEARL-H_B000.V000.P071
tags: [firmware, pearl-h-b000-v000-p071]
created: '2026-10-29'
---

# PEARL-H_B000.V000.P071

[SH-T](device-sh-t.md) firmware. Read through a [WiNet-S](device-winet-s.md), and once over RS485 without a module
([oliver-graf](installation-oliver-graf.md)), with two capability tests ([the first](../sources/sh25t-b000v000p071-3p-oliver-graf-anon-112917-battery-sbh400-meter-direct-lan-2-summary.md), [the second, in sunshine](../sources/sh25t-b000v000p071-3p-oliver-graf-anon-112917-battery-sbh400-meter-rs485-summary.md)); every other write went through a WiNet-S.

- **Over RS485 the forced charge and discharge follow at once**: 1249.5 W and 1249 W for 1250 W asked, each from a
  battery charging about 1500 W ([the run](../sources/sh25t-b000v000p071-3p-oliver-graf-anon-112917-battery-sbh400-meter-rs485-summary.md)).
- **The export limit held export at 1253 W under a 1250 W cap**, from 9740 W, over RS485; not judged, PV having moved
  2.8 kW across the measurement ([the run](../sources/sh25t-b000v000p071-3p-oliver-graf-anon-112917-battery-sbh400-meter-rs485-summary.md)).
- **13088, the feed-in ratio, is a write path here**: 69.8 % written read back 69.8 %, and
  [13074](register-13074.md) followed from 17900 W to 20890 W ([the run](../sources/sh25t-b000v000p071-3p-oliver-graf-anon-112917-battery-sbh400-meter-rs485-summary.md)).
- **The global MPP scan works**: tracker 2 from 656 V to 323 V after [30230](register-30230.md) = 0xAA; in
  `CONFIRMED_ON_FIRMWARE` ([the run](../sources/sh25t-b000v000p071-3p-oliver-graf-anon-112917-battery-sbh400-meter-rs485-summary.md)).

- **The inverter clock takes a write through a WiNet-S2**: set a minute ahead, it moved 59 s and ran on for 12 s from
  there, which a dongle's stale copy cannot, at [Adam Grieger](installation-adam-grieger.md)'s; so P071 is in
  `CONFIRMED_ON_FIRMWARE` for `CLOCK_CONTROL` ([the run](../sources/sh25t-b000v000p071-3p-adam-grieger-anon-542140-battery-sungrow-winet-lan-3-summary.md)).

- [Register 31211](register-31211.md) answers 0x55, and **the PV cut acts**: total DC power
  20421 W before, 28 W during, 20395 W after, at [ra1k-0](installation-ra1k-0.md), through a
  WiNet-S, whose behavioural leg is evidence. P071 is in `CONFIRMED_ON_FIRMWARE`. The T also has
  13018, which was not written.
- The write scale of [register 13074](register-13074.md): **stored as handed, at two
  houses**. Over RS485 a word of 600 read back 600 for 600 W, and the held 17900 written back was accepted ([oliver-graf](../sources/sh25t-b000v000p071-3p-oliver-graf-anon-112917-battery-sbh400-meter-direct-lan-2-summary.md)). At [GalKar](installation-galkar.md), exporting 2.5 kW, a word of 125 held export at 106.5 W
  ([second reading](../sources/sh15t-b000v000p071-3p-galkar-anon-301953-battery-sbh150-winet-lan-2-summary.md)); not read back, and 13088 read 0.5 % where 125 W is 0.8 %. At [ra1k-0](installation-ra1k-0.md) the probe declined to ask (20000 W held, and ten times
  that wraps into range), and with feed-in limitation off the dongle reported a written word
  back as handed, where B001 ignores the write. That fits too, through a WiNet-S.
- The forced discharge acts: 1252 W for 1250 W commanded, at [ra1k-0](installation-ra1k-0.md); the
  forced charge acts: 1248 W for 1250 W, at [GalKar](installation-galkar.md), from a battery already charging. From one discharging 120 W it
  stood at 0 W from 8 to 28 s after the command at [oliver-graf](../sources/sh25t-b000v000p071-3p-oliver-graf-anon-112917-battery-sbh400-meter-direct-lan-2-summary.md); why is open. **The PV cut acts there
  too**: 2247 W, 7 W, 1623 W, and at oliver-graf (2274 W, 0 W, 2396.5 W) ([second reading](../sources/sh15t-b000v000p071-3p-galkar-anon-301953-battery-sbh150-winet-lan-2-summary.md)).
- Three restarts: at [GalKar](installation-galkar.md) stopped in 2 s, running again 145 s and 181 s after
  the start command ([second](../sources/sh15t-b000v000p071-3p-galkar-anon-301953-battery-sbh150-winet-lan-2-summary.md)); at [ra1k-0](installation-ra1k-0.md) 2 s and 147.5 s.
- **33149/33150 (battery start power) are not there**: `0xFFFF` over RS485 at [oliver-graf](installation-oliver-graf.md)
  ([the reading](../sources/sh25t-b000v000p071-3p-oliver-graf-anon-112917-battery-sbh400-meter-direct-lan-summary.md)), as the capability table says, and in every register dump of an SH-T through a WiNet-S too. A block that
  answered at [GalKar](installation-galkar.md) and [ra1k-0](installation-ra1k-0.md) answered with that word: an answer is not a value.
- **No energy history**: 6100 and 6227-6637 answer `0xFFFF` over RS485 ([the reading](../sources/sh25t-b000v000p071-3p-oliver-graf-anon-112917-battery-sbh400-meter-direct-lan-summary.md)).
- **33048's upper bound is enforced**: at [ra1k-0](installation-ra1k-0.md), 26339 W was refused
  with 0x04 above the 26239 W maximum, and 13059 refused 51 %, 13058 101 %
  ([the reading](../sources/sh20t-b000v000p071-3p-ra1k-0-anon-941258-battery-sbh400-winet-wlan-3-summary.md)).
- Over RS485 33048 refused 29130 W over 29030 W, while **33047 and 13052 stored 100 W over their
  maximum** ([oliver-graf](../sources/sh25t-b000v000p071-3p-oliver-graf-anon-112917-battery-sbh400-meter-direct-lan-2-summary.md)).
- **33208 refuses through a WiNet-S** at [GalKar](installation-galkar.md), the check's write and five of
  the restore, outcome 5; read back at its original by the owner ([second reading](../sources/sh15t-b000v000p071-3p-galkar-anon-301953-battery-sbh150-winet-lan-2-summary.md)).
- **The charge window's 33209 refuses, over RS485 too**: its own word by 0x06 and 0x10, and 33215-33219, all 0x04 at
  [oliver-graf](../sources/sh25t-b000v000p071-3p-oliver-graf-anon-112917-battery-sbh400-meter-direct-lan-2-summary.md). So it is the firmware, not the dongle. Through a WiNet-S at [ra1k-0](installation-ra1k-0.md):
  the check's write and the restore's five, all of the value it held, were refused with 0x04, so the
  run ended with outcome 5 ([the reading](../sources/sh20t-b000v000p071-3p-ra1k-0-anon-941258-battery-sbh400-winet-wlan-3-summary.md)).

## Diagnoses

- [SH25T, Adam Grieger, the third reading, with the clock test](../sources/sh25t-b000v000p071-3p-adam-grieger-anon-542140-battery-sungrow-winet-lan-3-summary.md)
- [SH15T, B000.V000.P071, GalKar, second reading: the export limit in daylight](../sources/sh15t-b000v000p071-3p-galkar-anon-301953-battery-sbh150-winet-lan-2-summary.md)
- [SH15T, B000.V000.P071, FullHD23, a WiNet-S on Ethernet](../sources/sh15t-b000v000p071-3p-fullhd23-anon-084843-battery-unknown-winet-lan-summary.md)
- [SH15T, B000.V000.P071, jm493, a WiNet-S on Ethernet](../sources/sh15t-b000v000p071-3p-jm493-anon-005782-battery-sbh200-winet-lan-summary.md)
- [SH20T, B000.V000.P071, ra1k_0, a WiNet-S on WiFi](../sources/sh20t-b000v000p071-3p-ra1k-0-anon-941258-battery-sbh400-winet-wlan-summary.md)
- [SH20T, B000.V000.P071, ra1k_0, a WiNet-S on WiFi, with a capability test](../sources/sh20t-b000v000p071-3p-ra1k-0-anon-941258-battery-sbh400-winet-wlan-004-005-summary.md)
- [SH20T, B000.V000.P071, ra1k_0, a WiNet-S on WiFi, the PV cut confirmed](../sources/sh20t-b000v000p071-3p-ra1k-0-anon-941258-battery-sbh400-winet-wlan-2-summary.md)
- [SH15T, B000.V000.P071, GalKar, a WiNet-S on Ethernet, with a capability test](../sources/sh15t-b000v000p071-3p-galkar-anon-301953-battery-sbh150-winet-lan-summary.md)
- [SH20T, B000.V000.P071, ra1k_0, a WiNet-S on WiFi, outcome 5](../sources/sh20t-b000v000p071-3p-ra1k-0-anon-941258-battery-sbh400-winet-wlan-3-summary.md)
- [SH20T, B000.V000.P071, anonymous, an SBH100 through a WiNet-S2 on Ethernet](../sources/sh20t-b000v000p071-3p-anonymous-anon-313924-battery-sbh100-winet-lan-summary.md)
- [SH25T, B000.V000.P071, Oliver Graf, over RS485](../sources/sh25t-b000v000p071-3p-oliver-graf-anon-112917-battery-sbh400-meter-direct-lan-summary.md)
- [SH25T, B000.V000.P071, Oliver Graf, over RS485, second reading: the extended test](../sources/sh25t-b000v000p071-3p-oliver-graf-anon-112917-battery-sbh400-meter-direct-lan-2-summary.md)
- [SH25T, B000.V000.P071, Oliver Graf, over RS485, third reading: the extended test in sunshine, with a recording](../sources/sh25t-b000v000p071-3p-oliver-graf-anon-112917-battery-sbh400-meter-rs485-summary.md)
- [SH25T, B000.V000.P071, Adam Grieger, two SBR192 through a WiNet-S2: the PV cut and the MPP scan watched](../sources/sh25t-b000v000p071-3p-adam-grieger-anon-542140-battery-sungrow-winet-lan-summary.md)
