---
type: source
title: silent-unit-proxy-and-dongle-2026-12-20.md
source_path: raw/silent-unit-proxy-and-dongle-2026-12-20.md
ingested: '2026-12-20'
created: '2026-12-20'
tags:
  - proxy
  - winet-s
  - register-6100
---

# A silent unit with and without a Modbus proxy, 2026-12-20

Over VPN, reads only, at [bar12](../entities/installation-bar12.md) (no proxy) and [gerd](../entities/installation-gerd.md)
(through the modbus-proxy on his Home Assistant host). Source: `raw/silent-unit-proxy-and-dongle-2026-12-20.md`.

| Fact | Evidence |
| --- | --- |
| **A WiNet-S without a proxy loses nothing after a silent unit**: 200, 3 and 248 cost their own timeout, and the next read answers in under 0.1 s | bar12, 10:31 |
| The inverter's LAN port drops the connection on units 2, 3 and 248, and answers the next read in 0.1 s | bar12, 10:31 |
| **The proxy holds the link for about 20 s after a silent unit**, on its cable port as on its WiNet-S port | gerd, 10:36 |
| **Register 6100 asked first gets its answer through the proxy; asked right after a silent unit it gets none** | gerd, both ports |
| With a wait for the inverter after each lost read, the pack and the wallbox are found whichever unit is asked first | gerd, WiNet-S port |

## What it means

- The setup reads 6100 first, asks for the pack at unit 2 first behind a module, and waits for the inverter after a lost
  read (`custom_components/sungrow_modbus/subdevice_probe.py`).
- It answers [why one entry never read 6100 through a proxy](../queries/does-a-modbus-proxy-carry-6100.md).
- The price: behind a proxy each unit that is not there costs about 20 s of the setup.
