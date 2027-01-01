---
type: source
title: ac011e-01-own-address-2026-12-30.md
source_path: raw/ac011e-01-own-address-2026-12-30.md
ingested: '2026-12-30'
created: '2026-12-30'
tags: [wallbox, ac011e-01, transport, evcc, cross-reference]
---

# Whether an AC011E-01 answers Modbus at its own address

`raw/ac011e-01-own-address-2026-12-30.md` gathers what is known on reaching an AC011E-01 by
its own address: an owner's port check in discussion #828, four evcc discussions, evcc's
template and the KevinD987/sungrow-ac011e integration. All reported, none measured here.

| Finding | Held as |
| --- | --- |
| An AC011E-01 on WLAN, behind a P023 inverter: 502, 516 and 443 **refused** at its own address | the owner's check, #828; on `AC011K-AE-25_V1.7.186` by the app, its newest |
| Over its WLAN it serves the app and **OCPP**, no Modbus TCP | evcc #15079, #27215, #7104; no evcc report has one working |
| Modbus is **RTU over its RS485** at unit **248**: through the inverter's WiNet-S (unit 3 there), or through an RS485-to-TCP or -WLAN gateway (Waveshare, EW11) | evcc #15079, #7104, #27080 |
| A gateway on the RS485 means unwiring it from the inverter, which then no longer manages the wallbox | evcc #15079 |
| KevinD987's integration talks plain Modbus TCP, 502, unit 248, at "the wallbox's IP", and never names the link | its README and docs; gateway error codes handled, so read as a gateway |
| Whether an AC011E-01 firmware after 1.7.186 opens 516 as the AC22E-01 does | unknown: every own-address reading here is an AC22E-01 |

It touches the [wallbox](../entities/device-wallbox.md) page.
