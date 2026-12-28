---
type: source
title: ihomemanager-ihomemanager-sv930-001-00-p023-anonymous-port503.json
source_path: ../device-diagnosis/results/ihomemanager/ihomemanager-ihomemanager-sv930-001-00-p023-anonymous-port503.json
ingested: '2026-12-23'
created: '2026-12-23'
tags:
  - diagnosis
  - ihomemanager
  - anonymous
---

# iHomeManager, SV930.001.00.P023, anonymous, port 503

Read by the integration's diagnosis (schema 34), read only, attached to issue #815 by jellyneck84 with two screenshots.
**The sixth [iHomeManager](../entities/device-ihomemanager.md) read here**, protocol `AW0`, V1.0.1, unit 247. Source:
`device-diagnosis/results/ihomemanager/ihomemanager-ihomemanager-sv930-001-00-p023-anonymous-port503.json`.

| Reading | Register | Value |
| --- | --- | --- |
| connected devices / in fault | 8005 / 8006 | 2 / 0 |
| rated power / battery capacity | 8145 / 8147 | 10.0 kW / 12.8 kWh |
| battery charge and discharge maximum | 8151 / 8153 | 7.6 kW each |
| EMS mode | 8024 | 1 (self-consumption) |
| feed-in limitation / limit / ratio | 8028 / 8029 / 8031 | **0x55** / 7.3 kW / **60.0 %** |
| active power limitation | 8051 | 0 (no code) |
| charger mode / status | 8048 / 8552 | 0xA0 / 0 |
| grid / load | 8157 / 8159 | 0.49 / 0.47 kW |

- **8031 holds 60.0 % while 8028 reads off.** The owner's iSolarCloud shows feed-in control method *Total active power
  feed-in limit* at 60.0 %, so 8031 carries the app's ratio. The other units read with 8028 off held 0.0 % there and refused
  writes to it ([kev-wegn](ihomemanager-ihomemanager-sv930-001-00-p023-kev-wegn-port502-summary.md)).
- **What 8028 reports is open.** The integration decodes 0x55 as off, as evcc measured on P015 and every unit here reads it.
  If the app's limitation were on, either 8028 does not reflect it (a Modbus-side switch only), or this firmware encodes it
  differently. Whether the house's export is held at 7.3 kW (60 % of the array) is the measurement that tells.
- 8029, 7.3 kW, is a template field (`src/sungrow_modbus/ihomemanager/registers.py`), not in V1.0.2. The owner gives the
  PV array as 12.22 kWp (#815), and 60 % of it is 7.33 kW: 8029 is likely the limit in kW that the app derives from the
  ratio and the array's size.
- The owner attached Sungrow's *iHM Communication Protocol* V1.0.2 (2026-01-21); its 8028 is 1 on, 0 off. It is
  marked not to be redistributed, so it is not copied into `raw/`.
