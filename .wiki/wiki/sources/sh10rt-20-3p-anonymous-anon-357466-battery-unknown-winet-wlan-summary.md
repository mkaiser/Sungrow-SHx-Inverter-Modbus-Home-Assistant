---
type: source
title: sh10rt-20-3p-anonymous-anon-357466-battery-unknown-winet-wlan.json
source_path: ../device-diagnosis/results/inverter/sh10rt-20-3p-anonymous-anon-357466-battery-unknown-winet-wlan.json
ingested: '2027-01-01'
created: '2027-01-01'
tags:
  - diagnosis
  - sh10rt-20
  - sapphire-h-01011-51-05
  - winet-s
  - read-only
  - contention
---

# SH10RT-20 on 01011.51.05, anonymous, through a WiNet-S on WiFi: a link that drops at every block

The terminal diagnosis on library 1.1.0b1, read 2026-12-31 at 11:06 UTC (schema 35), read only. Attached to #842, whose
setup fails **on the inverter's own LAN port**; this document was read through the WiNet-S instead. Source:
`device-diagnosis/results/inverter/sh10rt-20-3p-anonymous-anon-357466-battery-unknown-winet-wlan.json`.

| | |
| --- | --- |
| Model | [SH10RT-20](../entities/device-sh-rt.md), type code `0x0E13`, three phase |
| Stand-in serial | `anon-357466` |
| Firmware | version 1 [`SAPPHIRE-H_01011.51.05`](../entities/firmware-sapphire-h-01011-51-05.md), version 2 `SAPPHIRE-H_03011.51.04`; 13250, 13265 and 13280 empty |
| Battery | 12.8 kWh, an [SBR128](../entities/device-sbr-battery.md) by the dongle's mDNS record, at 1 % |
| Transport | a [WiNet-S](../entities/device-winet-s.md) on WiFi |

- **The link dropped 2216 times.** In the block read test 27 of 40 blocks dropped the connection and then answered; eight
  answered throughout, 13250, 13265 and 13280 among them, and five were refused: 2613, 2629, 6227, 6417 and 6596. The
  register dump holds no value at all, which says nothing about the registers.
- **The identity block, 4952 to 5002, answered here in every round.** It is the one that resets the LAN session at setup, so
  the inverter does hold it ([contention](../concepts/contention.md)).
- **The cause is not known.** The owner knows of no other client. What the sessions of both paths have in common is the
  house: T-361 (Setup reset on LAN).
- 6100 got no answer once and a refusal once, so the verdict says *not determined*; the probe's refusal and the mDNS record
  name the dongle.
