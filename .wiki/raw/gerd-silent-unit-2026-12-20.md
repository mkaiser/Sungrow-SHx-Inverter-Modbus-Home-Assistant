# gerd's WiNet-S, 2026-12-20: what a silent unit costs the next question

Raw note, written right after the session. A WireGuard tunnel to the owner's site from the devcontainer,
through the modbus-proxy on the owner's Home Assistant host (the inverter's cable on one port, the WiNet-S
on another), beside his own entries. Reads only. The house was proven by the inverter's stand-in serial. No
car on the wallbox. Times are CET. No address or serial is in this note.

Purpose: T-214 (Missed sub-device at setup), its look for a pack, a wallbox and an EnergyBridge run against
real devices.

## 09:30 the look, 5 s timeout, in the order battery, wallbox, EnergyBridge

- Cable: battery True in 0.2 s; wallbox False in 10.0 s; EnergyBridge False in 5.0 s.
- WiNet-S: battery False in 10.0 s; wallbox False in 10.0 s; EnergyBridge False in 0.2 s. Right after, unit 3
  gave the control pilot (11.90 V) and the status (1).

## 09:31 single reads through the WiNet-S's port, one connection

Timeout 5 s, in this order: the wallbox look True in 0.1 s; unit 3 name AC22E-01 in 0.1 s; unit 200 (10740)
timeout in 5.0 s; unit 3 timeout in 5.0 s; unit 3 timeout in 5.0 s; unit 2 (10740) timeout in 5.0 s; unit 3
connection lost in 0.2 s; unit 2 word 1944 in 0.2 s.

Timeout 20 s, a new connection: the look True in 0.1 s; unit 3 name in 0.1 s; unit 200 timeout in 20.0 s; unit 3
connection lost in 0.2 s; unit 3 name in 0.2 s; unit 2 word 1944 in 0.1 s; unit 3 name in 0.1 s; unit 2 in 0.1 s.

Not told apart: whether the proxy or the dongle holds the link for those 20 s. Not read: the WiNet-S without
the proxy.
