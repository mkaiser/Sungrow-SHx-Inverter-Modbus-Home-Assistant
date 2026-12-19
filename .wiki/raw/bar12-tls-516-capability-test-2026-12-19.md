# bar12's SH10RT-20: the full capability test over TLS 516, and a window the dongle hid, 2026-12-19

The maintainer's session, over a VPN to bar12, times CET. SH10RT-20 (`anon-81257679535`,
SAPPHIRE-H_B001.V000.P023, SBR096). The stand-in was read and matched on the cable (502) and on the WiNet-S (516)
before the first write. The owner allows any test. Every holding word of the dump (487) was read over the cable
before and after.

## The run, 10:51:48-11:07:38, WiNet-S port 516, unit 1, exit 3

Options: `--restart --enable-export-limit --cut-pv --charge-window --discharge-window --import-limit`. Battery
2.3 %, PV 637 W.

| Check | Before | During | After | Verdict |
| --- | --- | --- | --- | --- |
| forced charge, 1250 W | 0 W | 1249 W | 0 W | did as told |
| PV cut | 695 W | 0 W | 622 W | did as told |
| forced-charging window | 0 W | 4099 W | -1907 W | did as told |
| discharge windows moved away | 1927 W | 0 W | 2188 W | did as told |
| import limit, 2740 W | 3369 W | 2667 W | 3352 W | did as told |

Restart: stopped after 2.1 s, running after 188.5 s, no poll without a connection. 32998 refused 0 and 5001, took
5000. 13050 took 2, 3 and 4. 33209 took its own word by 0x06. Not run at 2.3 %: forced discharge, charge ceiling,
export limit, both start thresholds. Two dropped connections, re-opened.

## What the restore left changed

The report said "Every setting this run touched was put back and read back at its original value". The cable said
otherwise: 33210-33214 held 13, 25, 13, 50, 59 before and 0, 0, 0, 0, 0 after. The run's snapshot, read through the
dongle, had 0 for all five, and the restore wrote those. Every other word was back (the clock, 5003-5005, and 5038
move by themselves). 33208 read 0x55 (schedule off) throughout, so the zeros had no effect.

11:08: the five words written back over the cable by 0x06, each read back; 11:10 all 487 words compared, back.

## Where the dongle's 0 comes from: the read's first register

With the cable holding 13, 25, 13, 50, 59, read through the dongle, the same on 516 and on 502:

| Read starts at register | Counts tried | 33210-33214 |
| --- | --- | --- |
| 33200, 33201, 33206, 33207, and the dump's 33184 x32 | 40, 20, 14, 9, 13, 8 | 13, 25, 13, 50, 59 |
| 33208, 33209, 33210, 33211 | 12, 7, 6, 5, 10, 4 | 0, 0, 0, 0, 0 |

The reads from 33208 on still gave 0 80 s after the cable's writes. The integration's poll and the capability test's
snapshot read 33208 x12. The diagnosis of 2026-12-18 over 516 shows both in one document: 0 in `readings`, the real
window in `register_dump`.

Not tried: other blocks, gerd's dongle, a WiNet-S2, whether the real values are forwarded or a second, fresher cache.
