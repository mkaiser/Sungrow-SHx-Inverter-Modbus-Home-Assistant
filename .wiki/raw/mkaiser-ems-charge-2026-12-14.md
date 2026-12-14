# The maintainer's SH10RT: a charge under External EMS, ended by the heartbeat, 2026-12-14

One-off script (`/tmp/ems808/charge_for.py`, not the capability test's engine) on the maintainer's SH10RT
(`anon-37323352958`, SAPPHIRE-H_B001.V000.P020, Pylontech Force H1), over its own LAN port, unit 1, one connection,
in the early afternoon (local time, CET), with the owner's leave; asked by T-190 (Timed rapid charge), #808. The
house's own Home Assistant may have been polling. Registers are register numbers; the script reads protocol
addresses one below.

## Before, 13:56 CET, read only

13050 = 0 (self-consumption), 13051 = 0xCC (stop), 13052 = 0, 13080 = 0, 13000 = 0x0040 (Running).
The pack: 13020 = 191.8 V, 13021 = 0, 13022 = 0 W, **13023 = 0.0 %**, 13024 = 96.0 %; 5214 = 0 W. 13001 =
0b101001. Holding 5639 refused with 0x02 at this address (read as holding, which it is not here).

## The run, 13:56:50-14:00:12 CET

Snapshot 13050 = 0, 13051 = 0xCC, 13052 = 0. Written in this order, each accepted: **13052 = 1000, 13051 = 0xAA,
13050 = 3, 13080 = 900**. Read every 5 s (`/tmp/ems808/run.jsonl`):

- At once 13050 = 3, 13051 = 0xAA, 13052 = 1000, **13080 = 900**: the documented maximum region (0-1000 s, V1.1.17)
  is taken, where only 60 had been written before.
- 5 s later 13000 = 0x4000 (External EMS) and **the pack charged at 1000 W**: 13022 = 1000 W (999 at times), 5214 =
  **-1000 W** (negative while charging here), steady for 3 minutes. 13023 stayed 0.0 % (50 Wh into an empty pack).
- **13080 counted down one per second from 900**: 895, 890, ... 784 at 13:58:46. One read of 13080 lost the
  connection (13:58:06), which reads as the house's own poller ([contention]).
- 13:58:51 **13080 written 60: accepted**, then 55, 50, ... 5.
- 13:59:52, ~61 s after: **13050 = 0, 13080 = 0, and 13051 = 0xCC and 13052 = 0**: the inverter left External EMS
  **and cleared the charge command and its power itself**. Battery 149 W at that read, 0 W 5 s later; 13000 back
  to 0x0040 (Running) at 13:59:57.
- Restore: 13050 = 0, 13051 = 0xCC, 13052 = 0 read back with nothing to write. Exit 0.

So External EMS obeys a charge command at a set power, 13080 takes 900, and when it runs out the inverter returns
to self-consumption and clears 13051/13052 by itself: a one-off charge the inverter ends, with no Home Assistant
needed at the end. One firmware, P020, wired.
