# gerd's SH8.0RT-V112: the capability test watches 13080 end a charge on P022, 2026-12-19

The capability test's EMS heartbeat check at gerd's SH8.0RT-V112 (`anon-00267885816`, SAPPHIRE-H_B001.V000.P022,
SBR096), over its own LAN port through his Modbus proxy and a VPN, unit 1, in daylight, his Home Assistant polling the
same inverter. Times CET. The owner allows any test; the stand-in was read and matched before the first write. Options:
`--ems-heartbeat --no-restart`. Every holding word of the dump (487) was read before and after.

Before: Running (13000 = 0x0040), PV 548 W, load 121 W, battery 15.4 % and charging at 353 W, 13050 = 0, 13080 = 0.

## The run, 11:45:33-11:52:21, exit 3

| Check | Before | During | After | Verdict |
| --- | --- | --- | --- | --- |
| EMS heartbeat, 40 s (13050 = 3) | 404 W | 1250 W | 0 W | did as it was told |
| charging start threshold, 1000 W | 391 W | 0 W | 430 W | did as it was told |
| forced charge, 1250 W (13050 = 2) | 364 W | -- | -- | could not tell: the write of 13052 timed out after 10 s |
| forced discharge, 1250 W | -387 W | 850 W, +-261 | -418 W | could not tell: changed, not to the value commanded |

**The charge ended by itself between 38 and 40 s after the write of 13080**, and 13050 read 0 then: the inverter had
left External EMS itself. Its own 20 s would have ended the charge at 20 s.

13050 took 2, 3 and 4. Eight controls read back at the specification's scale; 13074 kept its value, feed-in limitation
being off. 101 % was refused for 13058. 33047, 33048 and 13052 took and stored 4960 W (bound 4860), 33149 and 33150
1010 W (bound 1000). Three dropped connections, re-opened.

Every setting was put back and read back; of the 487 words only the clock (5004, 5005) and 5038 differed afterwards.
