# The single and block comparison with a cable beside it: gerd, 2027-01-01

Read only, over a VPN, 02:17-02:21 CET, `sungrow_modbus.read_framing` of 1.2.0b1 on a holding dump of its own, the
stand-in matched on every connection. SH8.0RT-V112, P022 (anon-002678), both paths through his Modbus proxy: the
cable first, then the WiNet-S.

| | cable | WiNet-S |
| --- | --- | --- |
| Holding words in the blocks | 487, in 1 s | 487, in 7 s |
| Compared alone | 487 in 34 s | 474 in 180 s (the budget), the last 13 (33538-33550) in a second run, 3 s |
| Differ, block then alone | none | 31222 800/0, 33546 9472/0, 33548 30336/0; 31216, 31226, 31227, 33042, 33050 65535/0; 5038 1325/1326 |
| Moved | 5005, 5038 | 5005 |
| Lost | none | none |

Block over the cable against block over the WiNet-S: equal at every word but 5005 (the clock) and 5038 (a measurement).
The eight are the eight of 2026-12-19, with the same words. 5038 moves by itself and was called `differs` by chance.
The window 33208-33214 read 85, 1, 0, 0, 0, 0, 0 both ways.

A first try at 01:45-01:55, with a large download over the same link, is no measurement of the dongle: single reads
took 1 to 5 s over the cable and timed out at 10 s through the dongle. The comparison ended at its budget after 48 of
485 words and said so.

The control, 02:21 CET: the maintainer's SH10RT (P020, anon-373233) on its LAN port, no dongle, the home LAN. 487 of 487
compared in 1 s; none differ, none moved, none lost. The diagnosis does not take the comparison there (6100 answers).
