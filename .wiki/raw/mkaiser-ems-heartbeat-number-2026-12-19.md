# mkaiser's SH10RT: the number External EMS heartbeat set from Home Assistant, 2026-12-19

A development Home Assistant (2026.12.2) with this repository's integration, one entry at the maintainer's SH10RT
(`anon-37323352958`, SAPPHIRE-H_B001.V000.P020), over its own LAN port, unit 1; another Home Assistant polled the same
inverter through a Modbus proxy. Every value below is an entity's state, every write a Home Assistant action. Times
CET. Fast tier 10 s, battery power 5 s.

Before: running, self-consumption, 13080 = 0, battery 5.7 %, charging at 212 W.

| Time | What | Result |
| --- | --- | --- |
| 12:16:30 | heartbeat set to 60 in self-consumption | refused, HTTP 400, the message naming the EMS mode entity; nothing written |
| 12:16:30 | EMS mode to External EMS, heartbeat to 60, power 1500 W, command charge | all taken |
| 12:16:42 | | charging at 1500 W; heartbeat 50, then 40 |
| 12:17:01 | heartbeat set to 40, nothing written after it | 40, then 30, 20, 10, one per poll |
| 12:17:39 | 39 s after | still charging at 1500 W in External EMS |
| 12:17:41 | 41 s after | heartbeat 0, self-consumption, command stop, power 0: set by the inverter |
| 12:17:51 | | battery at 304 W, then 229 W |

Every holding word of the dump (487) was read over the cable before and after:
only the clock (5004, 5005) differed.
