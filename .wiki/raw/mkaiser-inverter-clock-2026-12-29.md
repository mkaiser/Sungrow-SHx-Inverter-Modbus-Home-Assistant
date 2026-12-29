# The maintainer's SH10RT: the inverter's clock set and set back, 2026-12-29

The first watched write to the clock, holding registers 5000-5005, at `anon-373233`
(SAPPHIRE-H_B001.V000.P020), over the inverter's own LAN port, with the owner's leave for this one
check. The capability test's *inverter clock* check ran alone, driven from a script on the library
rather than from Home Assistant; nothing else was written.

Started 01:10:27 CET, more than an hour after the inverter's midnight.

| Step | Offset of the inverter's clock to UTC |
| --- | --- |
| before | 3599.7 s: on winter time (CET), about 0.3 s behind |
| six words written in one write, 60 s ahead | moved by 59.4 s |
| 12 s later | still ahead by it: the clock ran on from the written time |
| set back by its offset | 3599.6 s |
| about 20 to 30 s later, three reads | 3599.61, 3599.59, 3599.57 s |

Verdict of the check: *the inverter did as it was told*, "the clock moved 59 s and ran on for 12 s
from there". The restore that follows every check found the clock already at its offset, and the
snapshot was dropped.

## What it does not settle

- Any other firmware, and an SG.
- A write through a WiNet-S, and whether a dongle or the cloud sets the clock back later.
- The *Set clock* button in Home Assistant, which writes the same six registers.
