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
([the reading](../sources/sh10rs-b000v002p073-1p-kuzoncode-anon-290017-battery-sbh300-winet-wlan-summary.md)).

| Fact | Evidence |
| --- | --- |
| Device code 4212 at 4127, protocol version 368 at 4096, firmware `B2F100E_74013.S2.11` at 4128, a 20-character serial at 4097 | #806 |
| Switch status at 4161: 1 open, 2 closed; 1 as it powered up after an outage, 2 once closed | #806 |
| Channel 1 (the grid port) power at 4171, S32 low word first; the table says 0.001 kW, the reading is watts, the same integer | #806, against the inverter's meter power the same minute |
| Channel 2 is a second CT, carrying whatever the site wired to it (an AC-coupled array there) | #806 |
| Four energy counters at 4209-4215, 32-bit low word first, 0.01 kWh; they **reset when the bridge is energised** | #806 |
| **Dead while the house islands**: every register gone within ten seconds of the inverter going off-grid, back about a minute after the grid | #806 |
| It does not answer the wallbox serial at unit 3 | #806 |
| **Its forwarding unit follows the devices before it**: at an SH25T with two SBR192 and an EB80T, the WiNet-S2's device list forwards the packs at 2 and 3 and the bridge (COM1 address 246) at **4**; that dongle's mDNS record names the packs and not the bridge | #839, [the house's diagnosis](../sources/sh25t-b000v000p071-3p-adam-grieger-anon-542140-battery-sungrow-winet-lan-summary.md) for the mDNS record |
| Model `EB80S` at 4107, maker **`LAZZEN`** at 4117; switch, voltage, frequency, both channels' power and the four counters decode as the table says | [diagnosis](../sources/sh10rs-b000v002p073-1p-kuzoncode-anon-290017-battery-sbh300-winet-wlan-summary.md) |
| 4173 and 4184, the per-phase powers, repeat the channel totals on this single-phase bridge | [diagnosis](../sources/sh10rs-b000v002p073-1p-kuzoncode-anon-290017-battery-sbh300-winet-wlan-summary.md) |
| 4179 and 4190 read as currents at 0.01 A, and 4193 and 4201 as the channels' reactive power (the table's eight reactive registers, each channel's total then its phases): 1267 var beside 5.84 A at -9 W, and channel 2's 4566 W and 1933 var make 20.6 A against 20.68 A. Mapped as sensors | [diagnosis](../sources/sh10rs-b000v002p073-1p-kuzoncode-anon-290017-battery-sbh300-winet-wlan-summary.md), #806 |
| The window ends at 4250: 4138-4160 and 4251-4300 are refused | [diagnosis](../sources/sh10rs-b000v002p073-1p-kuzoncode-anon-290017-battery-sbh300-winet-wlan-summary.md) |
| The inverter reads the bridge's channel 2 as its meter's channel 2, and leaves it out of its load (13008) | [diagnosis](../sources/sh10rs-b000v002p073-1p-kuzoncode-anon-290017-battery-sbh300-winet-wlan-summary.md) |

In the integration it is a read-only device under the inverter
(`src/sungrow_modbus/energybridge/`, `custom_components/sungrow_modbus/energybridge_descriptions.py`),
mapped from the table, unavailable while dead and asked once a minute then
(`SungrowEnergyBridgeCoordinator`). The diagnosis asks unit 3 for its device code and reads the
whole window raw, serial masked (`document_probes.meter_unit`, `meter_from_dump`): that reading
is what confirms the map; it asks unit 4 too where unit 3 answered (`document_probes.AFTER_ANSWER`), once
the diagnosis's pinned library carries it.
The integration finds it at whichever unit its device code answers, by the sweep of the units behind the
dongle (`src/sungrow_modbus/sweep.py`), never at 2. Unit 3 is otherwise a [wallbox](device-wallbox.md)'s,
or a second pack's.

## What Sungrow's datasheet and guide add

From the datasheet Version 1 and the quick guide Ver13 ([summary](../sources/energybridge-datasheet-and-guide-ver13-summary.md)), not measured here:

- **The EB80T is the three-phase one**, for an SH5-25T; the EB80S is for an SH5.0-10RS. The SH-RT is not listed for
  either. **One EB80T has been read**, at unit 4 behind a WiNet-S2: model `EB80T` and maker `LAZZEN` in its text,
  device code **4213** (0x1075, the EB80S's plus one), firmware `B2F100E_74013.S2.09`, protocol version 368, three
  phase voltages at 4163-4165 (241.7, 239.9, 242.2 V), 49.98 Hz at 4170 and -75 W at 4171
  ([Adam Grieger's third reading](../sources/sh25t-b000v000p071-3p-adam-grieger-anon-542140-battery-sungrow-winet-lan-3-summary.md)).
  `MODELS` (`src/sungrow_modbus/energybridge/registers.py`) knows only 4212; the model is named by its text first.
- **It sits on the inverter's Meter port**, which is why the inverter polls the same block from 4096.
- **No EV charger is supported beside it**, so a [wallbox](device-wallbox.md) and a bridge should not meet at unit 3.
- **It takes the inverter's DO relay and RSD input** for its breaker and its status, and their own functions are off.
  The load adjustment settings (registers 13002 and 13011) drive a DO relay on an inverter without a bridge; at
  [KuzonCode](installation-kuzoncode.md) they read disabled and off
  ([the reading](../sources/sh10rs-b000v002p073-1p-kuzoncode-anon-290017-battery-sbh300-winet-wlan-summary.md)).
  What writing them does beside a bridge is untested.
- **Channel 2 (CT2) is for a third-party PV inverter**; a retrofitted Sungrow one reports through its own module
  instead, so channel 2 can be empty although a second array exists.
- It closes 1 to 10 minutes after the grid returns. #806 measured its registers back after about a minute.
- It asks for minimum firmware: `SUNSTONE-H_B000.V002.P066` (SH5.0/6.0RS) or P063 (SH8.0/10RS),
  `PEARL-H_B001.V001.P038` (SH5/10T), `PEARL-H_B000.V000.P068` (SH15-25T), `WINET-SV300.001.03.P031` and
  `WINET-SV200.001.00.P043`. P067 on an SH15T is one short.
