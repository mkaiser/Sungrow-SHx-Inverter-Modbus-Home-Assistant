# The app's rapid charge, seen over Modbus: mkaiser's SH10RT (P020), 2026-12-14

Times CET. Read only, over the inverter's own LAN port, while the house's Home Assistant kept polling.

## 17:46 set in iSolarCloud

*Schnellladung* (rapid charge): 25 % of the maximum power (the app shows 2.65 kW as the charge power), duration
0.5 h, saved.

## 17:47-17:49 read

Holding 13001-13100, 33001-33060 and 33201-33260, inputs 13001-13030, 5001-5010 and 5201-5220, then six reads 10 s
apart (one lost the connection at 17:48:06, the house's poller):

- **EMS untouched**: 13050 = 0 (self-consumption), 13051 = 0xCC (stop), 13052 = 0, 13080 = 0, as before the
  13:56 run.
- **Forced-charging schedule untouched**: 33208 = 0x55 (off), 33209 = 1, 33210-33213 = 10:00-20:02, 33214 = 100 %,
  the same words as the 2026-11-23 diagnosis (`...-mkaiser-...-lan-6.json`).
- **Nothing charges**: 13000 = 0x0008 (Standby), 13001 = 0b101000, the pack 191.8 V, 0 A, 0 W, 0.0 %; 5214 = 0.

So within 3 minutes of saving, the rapid charge showed in none of these registers, and the inverter stayed in
Standby with an empty pack after dark. Not settled: whether the app's command reaches the inverter at all while it
is in Standby, and whether it writes a register outside these ranges.

## 17:55 the app says it runs; the inverter says it does not

The app at 17:55: "Schnellaufladung läuft", battery 2.65 kW, grid 3.30 kW, house 645 W, SoC 2 %.

Read 17:53-17:56, the ranges above plus holding 13101-13150, 33061-33200, 33261-33300, 5000-5050 and inputs
5601-5650: against 17:47 **nothing changed** but the measured values. 13000 = 0x0008 (Standby), the pack 0 W at
0.0 %, 13050-13052 and 13080 as before. Load 13008 = 462 W and the meter's export 13010 = -484 W: the house imports
what it uses, so **no 2.65 kW charge is drawn**. The app's battery and grid figures are not what the inverter measures.

In the new ranges, with no earlier read to compare (from `/tmp/rapid/snap2-1755.json`): 13140-13146 =
0x55, 1, 10, 0, 20, 2, 100, the same words as 33208-33214; 33147 = 0xCC; 33277-33280 = 3000, 50, 200, 900;
33282 = 161; 5007 = 0xAA, 5008 = 1000.

## Correction: 17:46 was another site

The maintainer had set the 17:46 rapid charge on another site in iSolarCloud. So the reads 17:47-17:56 are this
inverter **without** a rapid charge: they are the baseline below.

## 18:28 set on this site: 50 % (the app: 5.30 kW), 0.5 h

Read 18:29:28, against the 17:55 baseline (all 620 registers), changed beyond the measured values:

| Register | 17:55 | 18:29 |
| --- | --- | --- |
| 13050 EMS mode | 0 | **4 (VPP)** |
| 13051 charge command | 0xCC | **0xAA** |
| 13052 its power | 0 | **5300** (W) |
| 13080 heartbeat | 0 | **543**, counting down |
| 33145 | 0 | 536, counting down with 13080 |
| 33146 | 0 | 4, as 13050 |
| 33147 | 0xCC | 0xAA, as 13051 |
| 33148 | 0 | **530**, 13052 in 0.01 kW |

Clock words 5003-5005 moved with the time. Read every 10 s, 18:30:04-18:31:04: 13080 and 33145 count down one per
second together (496 ... 435), so **the heartbeat runs in VPP as well**; 13000 went from 0x0008 (Standby) to
**0x0020 (Starting)** at 18:30:24; the pack still 0 W at 0.0 %; load 13008 about 3080 W and the meter importing the
same.

## 18:31-19:00 the charge, read every 10 s (printed on change)

- 18:31:53 13000 = **0x4000** (the code seen under External EMS, here under VPP) and the pack charges at **4501 W**,
  not the 5300 asked: the same ceiling as the 4500 W forced charge of 2026-11-07. 13021 = 65306 (-23.0 A).
- **The cloud tops the heartbeat up to 600 every five minutes**: 13080 and 33145 jumped back to about 600 at
  18:35:14, 18:40:15, 18:45:15 and 18:50:12 (first seen 543 at 18:29:28, so the first write was about 600 at 18:28).
- **No top-up at 18:55**; reads lost at 18:57:23 and 18:59:13 (the house's poller).
- 19:00:13, 600 s after the last top-up: **13050 = 0, 13051 = 0xCC, 13052 = 0, 13080 = 0, 33145-33148 = 0, 0, 0xCC,
  0**; 13000 = 0x0040 (Running). The pack 14.9 %, 2193 W (now covering the ~3 kW load).

So the app's 0.5 h rapid charge is VPP (13050 = 4) with a charge command at the asked power, under a 600 s heartbeat
the cloud keeps alive; **it ends by letting the heartbeat run out**, and the inverter clears mode, command and power
itself, as in the External EMS run at 14:00. Without the cloud it would end within 10 minutes.
