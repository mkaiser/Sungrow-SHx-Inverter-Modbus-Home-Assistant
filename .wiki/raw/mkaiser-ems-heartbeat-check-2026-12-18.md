# The maintainer's SH10RT: the capability test watches 13080 end a charge, 2026-12-18

The capability test's EMS heartbeat check at the maintainer's SH10RT (`anon-37323352958`,
SAPPHIRE-H_B001.V000.P020), over its own LAN port, unit 1, after dark (PV 0 W), battery 0.0 %, the
house's own Home Assistant polling alongside. Times CET. With the owner's leave; the stand-in was
read and matched before the first write. Options: `--ems-heartbeat --allow-dark --no-restart`.

## Waking it took 11 minutes

In low-SoC Standby (13000 = 0x0008) the test refuses to start (23:03, exit 2, nothing written). So a
script wrote 13017 first, twice:

- First, 23:10:11: 13017 = 0x55 found, 0xAA written. 13000 still 0x0008 at 23:20:13, and 13017 was put
  back to 0x55 at 23:20:15. The register was not read in between. The owner then heard the inverter
  switch and start; by 23:28 it was in Standby again, 13017 = 0x55.
- Second, 23:28:22: 0xAA written, read back 0xAA at once and at every read after. 13000 = 0x0008 until
  **23:39:26, 0x0020 (Starting), 664 s after the write**; 0x0040 (Running) at 23:40:51, 749 s after.
- 23:44:23, after the test, 13017 put back to 0x55 and read back; 23:44:38 Standby, 15 s later.

Why it took five times the 121-123 s of three earlier nights here is not known.

## The run, 23:41:11-23:44:21, exit 3

| Check | Before | During | After | Verdict |
| --- | --- | --- | --- | --- |
| EMS heartbeat, 40 s (13050 = 3) | 0 W | 1249 W | 0 W | did as it was told |

The check wrote 13052, 13050 = 3, 13051 = 0xAA, 13080 = 40, then nothing more. **The charge ended by
itself between 40 and 42 s after the write of 13080**, and 13050 read 0 then. Exit 3 because checks
were skipped, as at 0 % and without leave for the timed windows they must be. Every setting was put
back and read back at its original value. The link dropped 79 times, each re-opened, with the house's
Home Assistant polling the same port.
