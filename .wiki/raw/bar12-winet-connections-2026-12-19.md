# bar12's WiNet-S: how many Modbus connections it serves at once, 2026-12-19

The maintainer's go, at bar12's, 17:15:29-17:17:16 CET, read only. The WiNet-S (WiFi) of the SH10RT-20
(`anon-81257679535`, P023), the same WiNet-S that ran the capability test an hour before. One connection after another
was opened to unit 1 and left open; each read input register 5000 (the type code, 0x0E13) when it opened, then all open
ones read it at the same moment. A stage stopped at two connections without an answer, then closed all and waited 30 s.

| Stage | Served | Refused |
| --- | --- | --- |
| 502 alone | 3 | the 4th and the 5th |
| 516 alone (TLS) | 3 | the 4th and the 5th |
| 502 and 516 in turn (502, 516, 502, 516, 502) | 3 | the 4th (516) and the 5th (502) |

- A refused connection failed at once (13 to 61 ms), not by a timeout, and the three open ones went on answering.
- Three reads at the same moment took 9 to 29 ms each, on either port.
- The first read of a new connection took 16 to 96 ms on 502 and 993 to 1053 ms on 516, the TLS handshake included.
- 30 s after everything was closed a new connection on 502 was served, after each stage.

Not known: whether another client held a connection meanwhile, so three is what was free, at least. Not measured: the
inverter's own LAN port, a WiNet-S2, another dongle firmware, three clients that poll for long.
