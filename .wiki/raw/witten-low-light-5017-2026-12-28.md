# fwitten's SH10RT-V112 pair at first light: 5017 against the tracker sum, 2026-12-28

Read-only, over the site's tunnel, at each inverter's own LAN port
(192.168.205.247 unit 1, the master; 192.168.205.140 unit 2, the slave), both
on P023. The library's own reads (`SungrowInverter.async_update_tier`), one
connection per inverter, every 5 s, the owner's Home Assistant polling beside.
Times are CET. For T-272 (PV power below 5017).

## 08:52: both read 0 W at 5017 while tracker 1 carries power

| | 5017 total DC power | MPPT1 | MPPT2 | AC output (13034) | running state |
| --- | --- | --- | --- | --- | --- |
| master | 0 W | 342.6 V, 0.2 A (about 69 W) | 22.9 V, 0.0 A | 21 W | 0x0040 |
| slave | 0 W | 531.8 V, 0.2 A (about 106 W) | 369.2 V, 0.0 A | 42 W | 0x0040 |

Current is in steps of 0.1 A, so each tracker product is good to about half a
step times its voltage: 17 W on the master, 27 W on the slave.

A recording of the ramp runs from 08:52 to 10:30 (5017, both trackers'
voltage and current, 13034, battery power, the day's PV counter, running
state); its result is added below when it ends.

## 09:35, the recording so far: 5017 flickers before it holds

493 polls per inverter since 08:52, none failed; running state 0x0040
throughout.

- **Below about 100 W, 5017 reads 0 on every poll.** Master: 0 W on all polls
  from 08:52 to 09:16, while the tracker sum rose from 34 W to 92 W. Slave:
  0 W on all polls to 09:16:45, the tracker sum at 106 to 110 W.
- **From about 100 W to about 200 W it flickers**: single polls carry the real
  figure and the next reads 0 again. Master, first non-zero 09:16:00 (100 W,
  tracker sum 92 W), back to 0 W five seconds later; still dropping to 0 W at
  09:33:25 and 09:34:01 with the tracker sum at 197 W and 152 W. Slave, first
  non-zero 09:16:45 (144 W, tracker sum 110 W); last 0 W so far 09:22:05 at a
  tracker sum of 146 W.
- **The smallest non-zero 5017** is 100 W on the master and 134 W on the
  slave.
- **Where 5017 is not 0 it agrees with the tracker sum** within the current's
  resolution: 5017 minus the sum is 15 W on average on the master (169
  polls), 13 W on the slave (192 polls); the largest single difference 83 W.
- The day's PV counter (13002) still reads 0.0 kWh on both; too little energy
  yet to say whether it misses the dark stretch.

## 09:56: the day's PV counter stepped when 5017's integral reached 0.1 kWh

755 polls per inverter, none failed. The last 0 W at 5017: master 09:37:11
(tracker sum 151 W), slave 09:22:05 (146 W); nothing at 0 W from a tracker sum
of 200 W up.

| | 13002 stepped to 0.1 kWh at | 5017 integrated since 08:52 | the same with the tracker sum in place of each 0 W |
| --- | --- | --- | --- |
| master | 09:44:51 | 0.104 kWh | 0.129 kWh |
| slave | 09:42:51 | 0.100 kWh | 0.129 kWh |

Both integrals start at 08:52, with the counter at 0.0 and the trackers at 34 W
(master) and 106 W (slave), so a little energy before the first poll is in
neither. One step of the counter on each inverter: 13002 follows 5017's
integral, and so leaves out what 5017 does not report, about 0.025 to
0.03 kWh over this morning's ramp.

## 10:02: the second step, and the end of the recording

Stopped at 10:02 with 830 polls per inverter, none failed, the running state
0x0040 throughout; 5017 then at about 670 W on both. Polls at 0 W: 341 on the
master, 317 on the slave, none after 09:37:11.

| | 13002 stepped to 0.2 kWh at | 5017 integrated since 08:52 | the same with the tracker sum in place of each 0 W |
| --- | --- | --- | --- |
| master | 10:01:52 | 0.209 kWh | 0.233 kWh |
| slave | 09:59:52 | 0.199 kWh | 0.228 kWh |

Two steps on each inverter, each at 5017's integral: 13002 follows 5017.
