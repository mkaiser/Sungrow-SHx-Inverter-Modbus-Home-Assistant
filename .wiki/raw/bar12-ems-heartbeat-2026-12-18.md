# bar12's SH10RT-20: the capability test watches 13080 end a charge, 2026-12-18

The capability test's EMS heartbeat check, its first run on an inverter, at bar12's SH10RT-20
(`anon-81257679535`, SAPPHIRE-H_B001.V000.P023, SBR096), over its own LAN port through a VPN,
unit 1, after dark (PV 0 W), battery 0.0 %. Times CET. The owner allows any test, writes included;
the stand-in was read and matched before the first write. Options: `--ems-heartbeat --allow-dark
--no-restart`.

## Waking it

In low-SoC Standby (13000 = 0x0008) the test refuses to start (23:03, exit 2, nothing written). So a
script wrote 13017 first:

- 23:20:37 13017 = 0x55 found, 0xAA written; read back 0xAA a second later.
- 23:22:40 13000 = 0x0020 (Starting), 23:24:07 0x0040 (Running): 123 s and 210 s after the write.
- 23:27:43, after the test, 13017 put back to 0x55 and read back; 23:27:58 Standby, 15 s later.

## The run, 23:24:27-23:27:41, exit 3

| Check | Before | During | After | Verdict |
| --- | --- | --- | --- | --- |
| forced charge, 1250 W (13050 = 2) | 0 W | 1251 W | 0 W | did as it was told |
| EMS heartbeat, 40 s (13050 = 3) | 0 W | 1250 W | 0 W | did as it was told |

The heartbeat check wrote, in this order, 13052 = 1250, 13050 = 3, 13051 = 0xAA, 13080 = 40, then
nothing more. **The charge ended by itself between 40 and 42 s after the write of 13080**, and 13050
read 0 then: the inverter had left External EMS itself. Its own 20 s would have ended the charge at 20 s.

Exit 3 because checks were skipped, none failed: the battery at 0 % leaves nothing to discharge, and
the timed windows, the PV cut and feed-in limitation were not asked for. 13050 took 2, 3 and 4. Six
controls read back at the specification's scale; 13074 kept its value, feed-in limitation being off.
Every setting was put back and read back at its original value. One dropped connection, re-opened.
