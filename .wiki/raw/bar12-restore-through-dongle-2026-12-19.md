# bar12's SH10RT-20: the capability test's restore through the WiNet-S, checked over the cable, 2026-12-19

The maintainer at bar12's, times CET. SH10RT-20 (`anon-81257679535`, SAPPHIRE-H_B001.V000.P023, SBR096), the same
inverter on its own LAN port and on its WiNet-S, both port 502, unit 1. The stand-in was read and matched on the
cable before the first write. The owner allows any test; the maintainer gave leave for this one. After dark, PV 0 W.

## The pack charged first

The battery stood at 0.5 %, and the checks need more. 15:31-16:14, over the cable: 13052 = 4100 W, 13050 = 3,
13051 = 0xAA, 13080 = 120 written again every 30 s. Charged at 4100 W from the grid from 1.2 % to 35 %; then the three
settings put back and read back. All 487 holding words of the dump before and after: only the clock and 5038 moved.

## The run, 16:15:09-16:27:17, through the WiNet-S alone, exit 3

Options: `--allow-dark --enable-export-limit --charge-window --discharge-window --import-limit --ems-heartbeat
--no-restart`. Battery 35.2 %. The library is the tree at d350da5.

| Check | Before | During | After |
| --- | --- | --- | --- |
| forced charge, 1250 W | -3204 W | 1250 W | -3109 W |
| forced discharge, 1250 W | 3289 W | 1247 W | 3089 W |
| forced-charging window | -807 W | 4100 W | -806 W |
| discharge windows moved away | 810 W | 0 W | 3467 W |
| import limit, 3670 W | 4301 W | 3586.5 W | 4498 W |
| EMS heartbeat, 40 s | -1019 W | 1250 W, over by itself after 40 to 42 s | |

All did as told. 13058 took no 101 % (0x04); 33047, 13052, 33149 and 33150 took a word above their bound (4960 W,
4960 W, 1010 W, 1010 W), which through a dongle says nothing about what was stored. 33209, 33179, 13075, 13011 and
13002 took their own words.

Not run: 33048 (it holds 6500 W, above the 4860 W the device takes back now, so it was left out), the charge ceiling
(battery under 50 %), the export limit (the battery could not push the house into enough export), the PV cut (no
leave), both start thresholds, the restart (not asked for). One dropped connection, re-opened.

## The restore

46 settings in the snapshot. 26 were written back, each taken at the first attempt; 20 were left alone (7 never
written, 13 only ever sent their own word). Among the 26: 33210-33214, which the dongle still showed as the test's
16:14-16:39, 45 %, after the restore had written 13:25-13:50, 59 %; and 13074 (10000 W, the test had set 600 W)
with 13087 (off).

16:27, over the cable: all 487 holding words against the read before the run. Only the clock (5004, 5005) differed.

Not measured: a WiNet-S2, a restore after an interrupted run, and the registers between the run's writes and its
restore over the cable.
