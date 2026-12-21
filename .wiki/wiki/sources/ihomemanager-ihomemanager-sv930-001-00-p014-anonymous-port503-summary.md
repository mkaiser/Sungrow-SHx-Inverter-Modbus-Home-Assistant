---
type: source
title: ihomemanager-ihomemanager-sv930-001-00-p014-anonymous-port503.json
source_path: ../device-diagnosis/results/ihomemanager/ihomemanager-ihomemanager-sv930-001-00-p014-anonymous-port503.json
ingested: '2026-12-21'
created: '2026-12-21'
tags:
  - diagnosis
  - ihomemanager
  - anonymous
  - capability-test
---

# iHomeManager, SV930.001.00.P014, anonymous, port 503, with one extended-test run

Read 2026-12-21 at 10:37 UTC by Home Assistant's diagnosis (schema 33), posted to issue #786 and signed `anonymous`. **The fourth
[iHomeManager](../entities/device-ihomemanager.md) read here, and the oldest firmware.** Source:
`device-diagnosis/results/ihomemanager/ihomemanager-ihomemanager-sv930-001-00-p014-anonymous-port503.json`.

All 56 mapped registers and the gaps answered as on the other three; the document lists 55 readings, as schema 33 leaves out
8052's unset 0x7FFF. One inverter and a wallbox stand behind it.

| Reading | Register | Value |
| --- | --- | --- |
| connected devices / in fault | 8005 / 8006 | 3 / 0 |
| rated power / battery capacity | 8145 / 8147 | 10.0 kW / 10.1 kWh |
| max battery charge / discharge power | 8151 / 8153 | 2.0 / **0.0 kW** at 0 % |
| inverter / grid / load power | 8155 / 8157 / 8159 | 0.23 / 0.0 / 0.23 kW |
| grid import / export energy | 8176 / 8178 | 390.0 / 4.6 kWh |
| EMS mode, charge command / power | holding 8024, 8025 / 8026 | 1 self-consumption, 204 stop / 15.0 kW |
| feed-in limitation, limit, ratio | holding 8028, 8029, 8031 | 0x55 off, 4.9 kW, 0.0 % |
| VPP heartbeat | holding 8033 | 600 s |
| charger status, mode, enabled | 8552, holding 8048, 8049 | 1 idle, 0xA0 fast, 0xAA on |
| active limitation / ratio | holding 8051 / 8052 | 0 / 0x7FFF, no documented state |

## The extended test, 2026-12-11 08:52 UTC (outcome 3, nothing left changed)

- **8031 refused 1000 (100.0 %) with 0x04 while 8028 was off**, and refused its own 0 as well, as on
  [the third unit](ihomemanager-ihomemanager-sv930-001-00-p023-kev-wegn-port502-summary.md).
- The feed-in effect did not run: no export (inverters 160 W, house 160 W). The active limitation did not run: no safe value.
