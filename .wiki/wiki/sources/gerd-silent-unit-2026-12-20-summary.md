---
type: source
title: gerd-silent-unit-2026-12-20.md
source_path: raw/gerd-silent-unit-2026-12-20.md
ingested: '2026-12-20'
created: '2026-12-20'
tags:
  - winet-s
  - contention
  - gerd
---

# gerd's WiNet-S, 2026-12-20: what a silent unit costs the next question

Over VPN, through the modbus-proxy on [gerd](../entities/installation-gerd.md)'s Home Assistant host, reads only, no
car. For T-214 (Missed sub-device at setup). Source: `raw/gerd-silent-unit-2026-12-20.md`.

| Fact | Evidence |
| --- | --- |
| **A question to unit 200, which nobody answers on there, holds the link for about 20 s**: with a 5 s timeout the next three reads, of units that do answer, timed out too, and then the connection was lost | 09:31, 5 s |
| With a 20 s timeout the one read after it lost the connection, and everything after that answered | 09:31, 20 s |
| Asked first, the wallbox at unit 3 and the pack at unit 2 answer in 0.1 to 0.2 s | 09:31 |
| So a look in the order pack, wallbox missed both, though both were there | 09:30 |
| Over the cable the pack at unit 200 was found in 0.2 s | 09:30 |

## What it means

- The order pack, wallbox, EnergyBridge is also the order of a setup, and the pack's probe asks 200 before 2
  (`battery.probe_units`): behind such a link one setup can miss both. T-216 (Silent unit at setup) is about that.
- A look again starts with another device each time (`custom_components/sungrow_modbus/subdevice_retry.py`).
- **Not told apart**: the proxy and the dongle. Other houses' packs were found through a WiNet-S with no proxy, so
  it is not every dongle.
