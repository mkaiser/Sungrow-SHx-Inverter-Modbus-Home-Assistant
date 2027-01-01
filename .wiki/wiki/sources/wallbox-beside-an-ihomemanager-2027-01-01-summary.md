---
type: source
title: wallbox-beside-an-ihomemanager-2027-01-01.md
source_path: raw/wallbox-beside-an-ihomemanager-2027-01-01.md
ingested: '2027-01-01'
created: '2027-01-01'
tags: [wallbox, ac22e-01, ihomemanager, contention, evcc, cross-reference]
---

# A wallbox entry beside an iHomeManager: Eco Charging did not regulate

`raw/wallbox-beside-an-ihomemanager-2027-01-01.md` holds [WS](../entities/installation-ws.md)'s report in #816, what evcc's
users say of the same port, and what our entry does on it. Reported, not measured here.

| Finding | Held as |
| --- | --- |
| With the [wallbox](../entities/device-wallbox.md)'s entry loaded, the [iHomeManager](../entities/device-ihomemanager.md)'s commands reached the AC22E-01 only in part and Eco Charging did not regulate; with the entry disabled it did | one owner, one day, no log |
| Commands by hand in the app worked throughout | the same |
| The wallbox's sensors dropped out at times the day before | the same |
| The owner has a TLS tool of their own for the wallbox; whether it was connected, and whether the working mode was changed, is not said | open, asked in the reply draft |
| An AC22E-01 is not free on 516 while an inverter or an iHomeManager speaks to it | another owner, evcc #20739, plain Modbus on that port |
| Our entry keeps one session, reads 23 registers every 10 s, writes nothing, and opens a new session at the next poll after a loss, without a growing pause | `custom_components/sungrow_modbus/coordinator.py`, `src/sungrow_modbus/wallbox/device.py` |

How many clients the port serves is [open](../queries/how-many-clients-does-a-wallbox-serve.md).
T-378 (Wallbox entry disturbs iHomeManager).
