---
type: source
title: ihomemanager-ihomemanager-sv930-001-00-p023-maximo101-port503.json
source_path: ../device-diagnosis/results/ihomemanager/ihomemanager-ihomemanager-sv930-001-00-p023-maximo101-port503.json
ingested: '2026-12-22'
created: '2026-12-22'
tags:
  - diagnosis
  - ihomemanager
  - maximo101
  - wallbox
---

# iHomeManager, SV930.001.00.P023, Maximo101, port 503

Read 2026-12-21 at 22:41 UTC by a Home Assistant diagnostics download on 0.1.87 (schema 34), posted by Maximo101 to issue #786
(comment 7929371173), hand-trimmed like the others; its `data.diagnosis` section committed unchanged. **The fifth
[iHomeManager](../entities/device-ihomemanager.md) read here**, at [Maximo101](../entities/installation-maximo101.md), protocol
`AW0`, V1.0.1, unit 247. The same 762 input and 129 holding words answered as on the other four. Source:
`device-diagnosis/results/ihomemanager/ihomemanager-ihomemanager-sv930-001-00-p023-maximo101-port503.json`.

| Reading | Register | Value |
| --- | --- | --- |
| connected devices / in fault | 8005 / 8006 | 4 / 0 |
| rated power / battery capacity | 8145 / 8147 | 20.0 kW / 44.8 kWh |
| battery charge and discharge maximum | 8151 / 8153 | 13.8 kW each |
| EMS mode / charge command | 8024 / 8025 | 1 / 0xAA at 0 kW |
| feed-in limitation / limit | 8028 / 8029 | 0x55 / 15.0 kW |
| charger status / mode / enabled | 8552 / 8048 / 8049 | 6 / 0xA7 / **0x55** |
| charger power | 8594 | 0 W |

- **A charger that just finished reads 8049 = 0x55.** Status 6 (completed) matches the
  [AC22E-01](ac22e01-maximo101-anon-93060401442-wallbox-tls-summary.md) read a minute later, whose session had ended at 22:39
  UTC, and the owner says this unit manages it. The other unit with status 6 read 0xAA there, so 8049 alone does not tell
  whether a charger is attached; 8552 does. 8048 = 0xA7 as on that unit.
- The house is the [SH20T](sh20t-b000v000p073-3p-maximo101-anon-50230006211-battery-sungrow-winet-lan-summary.md) with two
  SBR224; its battery was under a forced discharge of 1080 W two minutes later, while the iHomeManager reported EMS mode 1.
- **The owner reports that it takes one Modbus connection at a time** (#786, 2026-12-21 22:53 UTC): their own integration and this
  one could not both read it. Not measured: T-244 (iHomeManager connections per port).
