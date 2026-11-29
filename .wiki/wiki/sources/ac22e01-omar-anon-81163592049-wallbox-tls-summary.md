---
type: source
title: ac22e01-omar-anon-81163592049-wallbox-tls.json
source_path: ../device-diagnosis/results/wallbox/ac22e01-omar-anon-81163592049-wallbox-tls.json
ingested: '2026-11-29'
created: '2026-11-29'
tags:
  - diagnosis
  - wallbox
  - ac22e-01
  - omar
  - tls
  - plausibility
---

# AC22E-01, Omar, over TLS on 516, unit 248

Read 2026-11-29 at 14:52 UTC from Home Assistant's diagnosis (schema 29), posted to issue #786. Source:
`device-diagnosis/results/wallbox/ac22e01-omar-anon-81163592049-wallbox-tls.json`.

| | |
| --- | --- |
| Installation | [Omar](../entities/installation-omar.md) |
| Model | [AC22E-01](../entities/device-wallbox.md), type code `0x3F80`, three phase, 16 A rated |
| Stand-in serial | `anon-81163592049` |
| Firmware | `LE-01.1E1.001.901.25`, as at gerd's and the anonymous AC22E-01 |
| Connection | Modbus TCP inside TLS, port 516, unit 248 |
| Charging power | 4140 W minimum, 11040 W maximum, three-phase mode |
| At the time | not charging, control pilot 11.98 V, lifetime 76.2 kWh, last session 1354 Wh |
| Found by | zeroconf; it also advertises itself over mDNS, heard by the inverter's diagnosis |

The owner: the wallbox is cabled to the LAN, but is reached only over WLAN; at its LAN address it does not answer.
The EMS runs through an iHomeManager. The SH10T's EV charger block, the charger access port included, reads 0xFFFF
([the inverter](sh10t-b001v001p041-3p-omar-anon-60905054500-battery-sbh100-direct-lan-summary.md)): nothing there
couples this wallbox to the inverter, and it was read as a standalone wallbox.

The register dump holds 178 input and 121 holding addresses.

## Plausibility

575 observations, 2026-11-28 17:35 to 2026-11-29 15:52. **Control pilot against status matched**, 553 events and
none against. Power against voltage times current (16 of 20), session and lifetime energy (2 of 3 trails), counters
never falling (15 of 20) and the inverter's load including the wallbox (0 of 3 steps) were still collecting.
Register 21313 read 0 throughout, with status 1 and a session energy of 4428 Wh standing.
