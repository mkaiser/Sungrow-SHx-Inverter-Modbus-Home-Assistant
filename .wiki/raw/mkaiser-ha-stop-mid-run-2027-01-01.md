# Home Assistant stopped mid part B, mkaiser, 2027-01-01

SH10RT (anon-373233) on P020, over the cable (direct LAN, unit 1), dev instance
(Home Assistant 2026.12.4, integration at 3c8724c). A second Home Assistant
polled the same inverter meanwhile. Times are CET. Battery 11-14 %, house
4.5-4.8 kW, PV 0.6 kW.

## Run 1, the code as of 3c8724c

- 14:00:08 all 487 holding words that answer read and saved (read only).
- 14:02:09 `sungrow_modbus.run_capability_test` called, mode extended.
- 14:02:21-14:02:58 twelve fields written: 13058 and 13057 (SoC limits), 13100,
  33047, 33048, 13074 with its switch, 13052, 33149, 33150, 13050, 13051.
- 14:02:58 step "forced charge at 1250 W".
- 14:03:10 SIGTERM to Home Assistant, 12 s into that step.
- 14:03:30.740 core: "Timed out waiting for shutdown jobs to complete, the shutdown
  will continue". Nothing had been put back before it: the check's watch was
  still under way.
- 14:03:30.746 the undo of the forced charge, three fields, each "connection is closed".
- 14:03:32 the process was over, 21.9 s after the signal.
- 14:04:33 read only: 13050 = 2, 13051 = 170 (0xAA, charge), 13052 = 1250, and their
  mirrors 33146-33148; state 0x0800 (forced), battery charging 1250 W from the grid. All
  other words as before: the checks before it had each put their own back.
- The snapshot was on the disk, 12 fields marked as moved.
- 14:04:56 Home Assistant started again. Log: "a capability test did not finish putting
  things back. 12 register(s) may still hold its values"; the repair was there and listed
  the twelve with their values.
- 14:05:09 repair confirmed: done in 4.6 s, about 3.1 s of it on the wire. Snapshot gone.
- Read only after it: every holding word as at 14:00:08, except 5004 and 5005 (the
  clock). Running; the battery discharged 4.3 kW again within 20 s.

The inverter closed the connection every 5 s throughout (at :x0.3 and :x5.3), and each
was opened again within 0.3 to 6.7 s.

## Run 2, every wait inside a check ends on a stop

Same house, same entry, with the change of the same day (`_wait` in
`capability_test/base.py`). Battery 14 % nominal.

- 14:10:37 Home Assistant started; no leftover. 14:10:38 the same action called.
- 14:10:48-14:11:20 eleven fields written, among them 13058, 33047, 33048, 13074, 13052,
  33149, 33150, 13050, 13051 (13057 was not in this run's list).
- 14:11:20 step "forced charge at 1250 W"; 14:11:32 SIGTERM, 12 s into it as before.
- 14:11:35 the process was over, 2.8 s after the signal. No "Timed out waiting for shutdown
  jobs", no snapshot left.
- Read only right after it: every holding word as at 14:00:08, except 5004 and 5005 (the
  clock) and 5038 (203 to 204, a value the test never writes). Running, discharging 4.2 kW.
