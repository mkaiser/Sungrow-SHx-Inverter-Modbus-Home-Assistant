# bar12's inverter read over its WiNet-S's 516 and 502, 2026-12-18

Read by the maintainer's session over a VPN to bar12, 20:27 to 20:29 CET, with this tree's library and nothing
written. The inverter (SH10RT-20, stand-in `anon-81257679535`) was proven by its serial on each port before the
rest. One session at a time: first Modbus inside TLS on 516 (certificate not verified), then plain Modbus TCP
on 502, both to the WiNet-S (WiFi), unit 1.

| | 516, TLS | 502, plain |
| --- | --- | --- |
| Blocks the integration polls (39) | 34 answered, 5 refused with 0x02 | the same 34, the same 5 |
| Addresses of the diagnosis's dump that answered | 1070 | 1070, the same ones |
| Addresses with no answer at all | 0 | 0 |
| Time for both, one session | 82 s | 77 s |

Refused on both: input 2612 x15, 2628 x15, 6226 x53, 6416 x42, 6595 x42 (protocol addresses).

The dump starts its reads every few registers, data point or not, and no start timed out on 516. Eight
registers read another value 80 s later: input 5020, 5601, 5605, 13008, 13010, holding 5004, 5005, 5038
(register numbers); holding 5004 and 5005 are the clock.

Not tried: a write, unit 2 (the battery), 516 with 502 switched off, another dongle or firmware.
