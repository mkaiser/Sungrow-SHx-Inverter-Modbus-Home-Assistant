---
type: source
title: ihomemanager-ihomemanager-sv930-001-00-p023-daniel-j-port503.json
source_path: ../device-diagnosis/results/ihomemanager/ihomemanager-ihomemanager-sv930-001-00-p023-daniel-j-port503.json
ingested: '2026-12-10'
created: '2026-12-10'
tags:
  - diagnosis
  - ihomemanager
  - daniel-j
---

# iHomeManager, SV930.001.00.P023, Daniel J, port 503

iHomeManager document, read 2026-12-10 at 19:03 UTC, after dark, by a plain *Diagnosis: start* in
Home Assistant, integration 0.1.70, posted to issue #786 as a diagnostics download; its
`data.diagnosis` section is committed unchanged. **The second iHomeManager measured here**, on
newer firmware. Source: `device-diagnosis/results/ihomemanager/ihomemanager-ihomemanager-sv930-001-00-p023-daniel-j-port503.json`.

| | |
| --- | --- |
| Device | [iHomeManager](../entities/device-ihomemanager.md), type code `0x072A` |
| Installation | [Daniel J](../entities/installation-daniel-j.md) |
| Application software | `iHomeManager-SV930.001.00.P023` |
| Path | Modbus TCP, port **503**, unit 247 |
| Protocol version | V1.0.1 (8003, raw `0x01000100`) |

## What answered

All 56 fields of the map, and in the dump exactly the registers the
[first unit](ihomemanager-ihomemanager-sv930-001-00-p020-anonymous-port503-summary.md) answered: 249
inputs and 30 holdings. No capability test ran: its two permissions read on, their default, and the
run was not an extended one.

| Reading | Register | Value |
| --- | --- | --- |
| protocol number | 8001 | "AW0" |
| connected devices / in fault | 8005 / 8006 | 2 / 0 |
| total rated active power | 8145 | 10.0 kW |
| total rated battery capacity | 8147 | 12.8 kWh |
| battery power range | 8149 | 10.6 kW |
| max battery charge / discharge power | 8151 / 8153 | 7.6 / **0.0** kW |
| inverter / grid / load active power | 8155 / 8157 / 8159 | -0.02 / **0.87** / 0.86 kW |
| battery power, battery level | 8161, 8163 | 0.0 kW, 10 % |
| grid import / export energy | 8176 / 8178 | 1496.3 / 1838.9 kWh |
| voltages A, B, C | 8555-8557 | 383.7, 385.2, 384.6 V |
| phase-to-neutral voltages | 4358, 4360, 4362 | 220.8, 222.2, 223.0 V |
| phase powers A, B, C | 8559, 8561, 8563 | 73, 643, 163 W |
| output type | 8554 | 0 |
| channel 2 phase powers | 8569-8574 | 0 |
| charger status / power | 8552 / 8594 | 0, not a documented code / 0 W |
| EMS mode | holding 8024 | 1, self-consumption |
| charge command / power | holding 8025 / 8026 | 0xCC (stop) / 0.0 kW |
| feed-in limitation / limit / ratio | holding 8028 / 8029 / 8031 | 0x55 off / 0.0 kW / 0.0 % |
| VPP heartbeat | holding 8033 | 600 s |
| start/stop | holding 8047 | 0, not a documented code |
| charger mode / enabled | holding 8048 / 8049 | 0xA0 fast charging / 0x55 off |
| active power limitation / ratio | holding 8051 / 8052 | 0 / 0x7FFF |

## What it settles, and what it raises

- **8157 reads positive while the house imports**: with the battery at 0.0 kW, the inverters'
  -0.02 kW and the grid's 0.87 kW add up to the load's 0.86 kW. The three phase powers are
  positive too and sum to 879 W, so 8559-8564 carry the same sign. Export has not been read.
- **8554 reads 0 on a second three-phase site**, so 0 is not "single phase" there.
- **8047 = 0, 8051 = 0 and 8052 = 0x7FFF on both units**: what an iHomeManager holds before
  anybody sets them, not one unit's state. The active power limitation's readback is therefore
  skipped on both (`src/sungrow_modbus/ihomemanager/capability_test.py`).
- **8153 reads 0.0 kW with the battery at 10 %**, where the first unit read 20.0 kW at 85 %: it looks
  like what may be discharged now rather than a rating. One reading each.
- **8552 = 0 with the charger off and no charger power**: no document lists the code. There is no
  Sungrow charger: the owner has a Hager witty share (#786, 2026-12-11), so these are the values with none.
- **Inputs 8645-8650 hold a masked text again**, whose stand-in matches no device diagnosed here.
  Input 8657, beside them and undocumented, reads 100 where the first unit read 50; 8655 and 8656
  read 16384 and 1000 on both.
- **The download is named "iHomeManager (protocol 0)"** although 8001 reads "AW0": 0.1.70 made the
  name at setup from the two words high first, which ends at the NUL. `src/sungrow_modbus/discovery.py`
  reads them low word first now; an entry added before keeps its title.
