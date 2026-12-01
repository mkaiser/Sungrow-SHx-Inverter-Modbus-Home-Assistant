# The maintainer's SH10RT: what units 200 and 2 answer without a Sungrow pack (2026-12-01)

T-149 (Pack evidence follow-ups)'s live check. The maintainer's SH10RT (`anon-37323352958`,
firmware B001.V000.P020, Pylontech Force H1, no SBR), over its own LAN port, unit 1. Read-only:
`battery.search_units` as Home Assistant's setup runs it (input register 10741, the pack voltage,
at unit 200 then unit 2), from the dev container through a fresh TCP connection. The maintainer's
production Home Assistant polls the same inverter through its proxy throughout.

## Run 1, 17:33 CET

- Unit 1: the serial read answered (stand-in confirmed).
- Unit 200: `ModbusConnectionError`, "Connection lost before response was received".
- Unit 2: the same.
- `pack_probe_states`: both `no answer`; `no_sungrow_pack` false, so `battery-unknown`.

The inverter dropped the connection instead of answering with an exception: no refusal.

## Run 2, 17:35 and 17:37 CET, each unit on a fresh connection after 90 s of quiet

| CET | read | result |
| --- | --- | --- |
| 17:35:42 | unit 1, 5000 | answered `0x0E03` |
| 17:35:42 | unit 200, 10741 | connection lost before response, after 0.5 s |
| 17:35:42 | unit 1, 5000, same connection | answered `0x0E03` (the client reconnected) |
| 17:37:13 | unit 1, 5000 | answered `0x0E03` |
| 17:37:13 | unit 2, 10741 | connection lost before response, after 0.2 s |
| 17:37:13 | unit 1, 5000, same connection | answered `0x0E03` |

Two of two at each unit (runs 1 and 2), under 1 s each time, with unit 1 answering immediately
before and after. Not contention, which fails at moving addresses: on its own LAN port this
inverter closes the TCP connection when asked for a unit id with no device behind it, rather than
sending an exception. `failure_state` reads that as `no answer`, so under T-137 (Pack probe
evidence)'s rule this house can never be named `battery-thirdparty`, by either producer.
