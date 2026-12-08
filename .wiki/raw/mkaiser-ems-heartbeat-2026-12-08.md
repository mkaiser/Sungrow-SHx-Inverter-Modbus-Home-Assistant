# The maintainer's SH10RT: the external-EMS heartbeat, 13080, 2026-12-08

One-off scripts (not the capability test's engine) on the maintainer's SH10RT
(`anon-37323352958`, SAPPHIRE-H_B001.V000.P020, third-party battery), over its own LAN port,
unit 1, one connection per script, in the afternoon (local time, CET). The dev instance was down;
the house's own Home Assistant may have been polling. The owner asked for the question to be
settled, which is leave for the writes below. Holding 13050 is the EMS mode, holding 13080 the
register V1.1.17 names "External EMS heartbeat, 0-1000 s, default 20 s"; read at protocol 13049
and 13079. 13000 is the running state (input, protocol 12999).

## Read only, 15:14:00-15:15:00

Every 10 s for 60 s: 13050 = 0 (self-consumption), **13080 = 0**, 13000 = 0x0040 (Running), all
seven reads alike.

## A: a heartbeat written in self-consumption, 15:15:25-15:16:55

In EMS mode 0, 13080 written 60: **accepted** (no exception). Read every 5 s for 90 s: **0 at the
first read, 5 s later, and 0 throughout**; 13050 stayed 0 and 13000 0x0040. Nothing to put back
(read 0 at the end). So in self-consumption the word is taken and not held -- a countdown from 60
would still read about 55 after 5 s -- or it is held somewhere 13080 does not show.

## B: External EMS with a heartbeat, 15:17:24-15:19:50

Before: 13050 = 0, 13080 = 0, 13051 = 0xCC (204, stop), 13000 = 0x0040, battery (5214) 0 W.

- 15:17:24 **13050 written 3: accepted.** 3 s later 13050 = 3, 13000 = **0x4000** (External EMS
  mode), and **13080 = 17**: entering External EMS started a countdown of its own, from the
  documented default of 20 s.
- 15:17:27 **13080 written 60: accepted.** Read every 5 s: 55, 50, 45, 40, 35, 30, 25, 20, 15, 10, 5
  -- **one count per second**, from the word written.
- 15:18:28, ~61 s after the write: **13050 = 0 and 13080 = 0**. The inverter put the EMS mode back
  to self-consumption itself when the count ran out; 13000 still read 0x4000 at that read and
  **0x0040 (Running) 5 s later**. Nothing wrote 13050 in between.
- 13051 stayed 0xCC and the battery 0 W throughout, so External EMS without a command moved nothing
  here.
- Two reads lost the connection (15:18:48 and 15:18:53, at moving registers), which reads like the
  house's own poller, not a refusal ([contention](../wiki/concepts/contention.md)).
- Restore: 13050 = 0 and 13080 = 0 read back at 15:19:30 with nothing to write; 15:19:50 the same,
  13000 0x0040.

So 13080 is **the seconds left before External EMS falls back to self-consumption**: written to set
it, counting down once a second, and taking 13050 back to 0 at zero. Outside External EMS it holds
nothing (A above).
