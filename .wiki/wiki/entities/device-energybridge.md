---
type: entity
title: Sungrow EnergyBridge (EB80S)
tags: [energybridge, eb80s, meter, sub-device, winet-s]
created: '2026-12-13'
---

# Sungrow EnergyBridge (EB80S)

A whole-home-backup unit: changeover, breaker, meter, bypass and CT in one. Behind a
[WiNet-S](device-winet-s.md) it answers at **forwarding unit 3** (device address 246 in the
dongle's device list) as the **standard Sungrow meter block from 4096**, the window the inverter
itself polls (4096 x 42, 4161 x 32, 4193 x 26) and serves. "EnergyBridge" appears nowhere in the
SH protocol document. The map is the dongle's point table, quoted in #806; one diagnosis, at
[KuzonCode](installation-kuzoncode.md)'s, confirms every field the integration reads
([the reading](../sources/sh10rs-b000v002p073-1p-kuzoncode-anon-29001730873-battery-sbh300-winet-wlan-summary.md)).

| Fact | Evidence |
| --- | --- |
| Device code 4212 at 4127, protocol version 368 at 4096, firmware `B2F100E_74013.S2.11` at 4128, a 20-character serial at 4097 | #806 |
| Switch status at 4161: 1 open, 2 closed; 1 as it powered up after an outage, 2 once closed | #806 |
| Channel 1 (the grid port) power at 4171, S32 low word first; the table says 0.001 kW, the reading is watts, the same integer | #806, against the inverter's meter power the same minute |
| Channel 2 is a second CT, carrying whatever the site wired to it (an AC-coupled array there) | #806 |
| Four energy counters at 4209-4215, 32-bit low word first, 0.01 kWh; they **reset when the bridge is energised** | #806 |
| **Dead while the house islands**: every register gone within ten seconds of the inverter going off-grid, back about a minute after the grid | #806 |
| It does not answer the wallbox serial at unit 3 | #806 |
| Model `EB80S` at 4107, maker **`LAZZEN`** at 4117; switch, voltage, frequency, both channels' power and the four counters decode as the table says | [diagnosis](../sources/sh10rs-b000v002p073-1p-kuzoncode-anon-29001730873-battery-sbh300-winet-wlan-summary.md) |
| 4173 and 4184, the per-phase powers, repeat the channel totals on this single-phase bridge | [diagnosis](../sources/sh10rs-b000v002p073-1p-kuzoncode-anon-29001730873-battery-sbh300-winet-wlan-summary.md) |
| 4179 and 4190 read as currents at 0.01 A, and 4193 and 4201 as the channels' reactive power (the table's eight reactive registers, each channel's total then its phases): 1267 var beside 5.84 A at -9 W, and channel 2's 4566 W and 1933 var make 20.6 A against 20.68 A. Mapped as sensors | [diagnosis](../sources/sh10rs-b000v002p073-1p-kuzoncode-anon-29001730873-battery-sbh300-winet-wlan-summary.md), #806 |
| The window ends at 4250: 4138-4160 and 4251-4300 are refused | [diagnosis](../sources/sh10rs-b000v002p073-1p-kuzoncode-anon-29001730873-battery-sbh300-winet-wlan-summary.md) |
| The inverter reads the bridge's channel 2 as its meter's channel 2, and leaves it out of its load (13008) | [diagnosis](../sources/sh10rs-b000v002p073-1p-kuzoncode-anon-29001730873-battery-sbh300-winet-wlan-summary.md) |

In the integration it is a read-only device under the inverter
(`src/sungrow_modbus/energybridge/`, `custom_components/sungrow_modbus/energybridge_descriptions.py`),
mapped from the table, unavailable while dead and asked once a minute then
(`SungrowEnergyBridgeCoordinator`). The diagnosis asks unit 3 for its device code and reads the
whole window raw, serial masked (`diagnosis_document.meter_unit`, `meter_from_dump`): that reading
is what confirms the map. Unit 3 is otherwise a [wallbox](device-wallbox.md)'s.
