# A network search that found nothing, and one that missed the cable, at bar12, 2026-12-19

Read only, times CET. bar12's SH10RT-20 (`anon-81257679535`) answers at two addresses: its own LAN port and its WiNet-S,
the dongle on WiFi. The searching machine was the maintainer's, on the site's WiFi, the dev container inside it.

17:28, the setup flow of 0.1.76 in a Home Assistant at the site: one inverter found, at the WiNet-S's address alone; the
LAN port was not in the list. The list said of the WiNet-S that its hardware prefix, B0:B2:1C, is not Sungrow's, "so
something here is relaying: a Modbus proxy, or a forwarded port". Nothing relays there; the router names the dongle
`espressif-sungrow`. That Home Assistant's log was not read, so which step lost the LAN port is not known.

From 17:40, the library's `async_sweep` of the /24 on port 502 from the dev container:

| Event loop | Sockets at once, timeout | Sweeps | Found both | Found neither |
| --- | --- | --- | --- | --- |
| normal | 64, 1.0 s | 12 | 10 | 2 |
| normal, a later run | 64, 1.0 s | 22 | 22 | 0 |
| normal, the same run | 64, 128 and 254, 2.5 s | 22 each | 22 each | 0 |
| asyncio debug | 64, 1.0 s | 8 | 7 | 1 |
| asyncio debug | 128, 2.5 s | 8 | 8 | 0 |

40 single connects to each address, 8 s allowed: all succeeded. 6 to 16 ms each, but one to the LAN port took 1017 ms.
That is TCP's first resend of a lost packet, due after one second, which a limit of 1.0 s rules out. The losses came in
bursts, so the runs do not rank the settings against each other.
