# A WiNet-S answers by the read's first register: bar12 and gerd, 2026-12-19

Read only, over a VPN, 11:14-11:20 CET, the stand-in matched on every connection. All 487 holding words of the
diagnosis's dump, read over the cable, then through the WiNet-S in the dump's blocks (up to 32 registers) and one
register at a time, then over the cable again. bar12: SH10RT-20, P023, WiNet-S on 502. gerd: SH8.0RT-V112, P022, both
paths through his Modbus proxy.

| | bar12 | gerd |
| --- | --- | --- |
| Dongle's blocks against the cable | all equal | all equal but 5038, a measurement that moves |
| Dongle's single registers, wrong | 18 | 8 wrong, 2 lost (13095, 13096), 5038 again |

Single reads that were wrong, cable then dongle. bar12: 13080 0/300, 31204 170/85, 31222 1000/0, 33145 0/300, 33146
0/4, 33210-33214 13, 25, 13, 50, 59/0, 33541 161/0, 33542 2000/0, 33545 160/0; 31216, 31226, 31227, 33042, 33050
65535/0. gerd: 31222 800/0, 33546 9472/0, 33548 30336/0; 31216, 31226, 31227, 33042, 33050 65535/0.

Reads of growing length ending on each wrong register gave the cable's word from some first register on and the wrong
one from another, whatever the length: 31222 wrong from 31221 and 31222, right from 31216-31220; 31216 wrong from
31213-31216; 33210-33214 wrong from 33208 on; 33545 at bar12 wrong from 33541-33543 and 33545, right from 33539, 33540
and 33544.

Not measured: a WiNet-S2, input registers, whether a block read right after a write through the dongle is current.

The capability test with the comparison built in, a dry run at bar12 over 502 (nothing written): the five window words
read 0 alone and 13, 25, 13, 50, 59 in a block, so all five were left out and the charge window check did not run.
