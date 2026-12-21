# gerd's inverter, 2026-12-21: the charger access port written over Modbus

Raw note. For T-239 (Detach wallbox by click). The maintainer started the session, with gerd's OK. A WireGuard tunnel
from the devcontainer (the site's /24 only), through the modbus-proxy on the owner's Home Assistant host: the inverter's
cable on one port, the WiNet-S (with the wallbox at unit 3) on the other; the wallbox also at its own address over TLS.
The host proven by its SSH key, the inverter by its stand-in, `anon-00267885816`. Nobody on site, no car. Register
numbers; the protocol address is one lower. Times are CET. Its firmware was not read again this session;
`SAPPHIRE-H_B001.V000.P022` was read on 2026-12-13.

- 17:52 both `sungrow_modbus` entries in gerd's Home Assistant disabled; no test was running.
- 17:52:55 as found: 33538-33550 `[85, 161, 85, 160, 19, 29188, 27392, 160, 9472, 27398, 30336, 27399, 170]`. Unit 3:
  21203-21204 `[0, 0]`, 21211-21212 `[1, 1]`, status 21317 = 1 (idle), control pilot 21312 = 1191 (11.91 V, no car).
  6100 answers on the inverter's path (a cable). The wallbox and the inverter's holding 33501-33600 saved to a file.
- 17:53:45 **33539 = 161 written (the value held), FC 6, over the cable: taken.** Reads 161; nothing moved.
- 17:54:01 **33539 = 85 written: taken**, reads 85 in the same session. 17:54:09 on a fresh session the block as found but
  for 33539 = 85. Unit 3 through the WiNet-S: no answer (10 s), and again at 17:56:11.
- 17:56:29 unit 1 through the WiNet-S, asked alone, answers: 33539 = 85. (Asked right after the silent unit 3 it timed out
  twice.)
- 17:56:30 the diff against the file, detached: 33539 161 -> 85, and the wallbox's clock and uptime. Nothing else.
- 17:57:06 **33539 = 161 written: taken**, reads 161. 17:57:15-17:57:25 unit 3 still silent; 17:58:12 it answers, as found.
- 17:58:13 the diff: only the wallbox's clock, uptime and one input word that moves by itself. All as found.
- 17:59 both entries enabled again and loaded; no control changed, nothing unavailable; the tunnel down.

Not looked at: iSolarCloud during the change; 162 over Modbus; a write with a car plugged in or charging; a write through
the WiNet-S; whether 85 survives a restart of the inverter.
