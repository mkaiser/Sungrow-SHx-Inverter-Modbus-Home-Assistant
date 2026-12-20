# A silent unit with and without a Modbus proxy, 2026-12-20

Raw note, written right after the session. Two owners' sites over WireGuard from the devcontainer, one after
the other, reads only. Each house was proven by the inverter's stand-in serial. Times are CET. No address or
serial is in this note. For T-216 (Silent unit at setup), after `gerd-silent-unit-2026-12-20.md`.

## 10:31 bar12, no proxy

WiNet-S, port 502, one connection, timeout 5 s and again 25 s: unit 2 (10740) answers in under 0.1 s; unit 200, unit 3
(21200, six words) and unit 248 time out after the whole timeout; the read right after each, of unit 2 or of the type code
at unit 1, answers in under 0.1 s every time.

Cable, timeout 5 s: unit 200 answers in 0.1 s; units 2, 3 and 248 end in a lost connection after 0.1 to 5.0 s; the read
of unit 1 or 200 right after answers in 0.1 s every time.

## 10:36 gerd, through the modbus-proxy, the library's own timeout (10 s)

The same on both of its ports, the cable's and the WiNet-S's:

- 6100 asked first: answered on the cable, refused (0x02) on the WiNet-S, in 0.1 s.
- Unit 4, silent: timeout in 10.0 s. 6100 right after: timeout in 10.0 s. Then the type code at unit 1: connection lost in
  0.1 to 0.2 s, and answered on the next ask and every one after it.

The look with the wait for the inverter after each lost read (`subdevice_probe.Prober`):

- WiNet-S, 200 asked before 2: pack found in 20.8 s, wallbox in 0.1 s. 2 asked first: pack in 0.3 s, wallbox in 0.1 s.
- Cable, 200 first: pack in 0.2 s; the wallbox, which is not there, False after 40.6 s. 2 first: pack in 20.5 s.
