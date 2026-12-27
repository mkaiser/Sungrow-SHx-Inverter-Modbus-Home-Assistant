---
type: source
title: ihomemanager-ihomemanager-sv930-001-00-p023-anonymous-port503-2.json
source_path: ../device-diagnosis/results/ihomemanager/ihomemanager-ihomemanager-sv930-001-00-p023-anonymous-port503-2.json
ingested: '2026-12-27'
created: '2026-12-27'
tags:
  - diagnosis
  - ihomemanager
  - anonymous
  - capability-test
---

# iHomeManager, SV930.001.00.P023, anonymous, port 503, second reading: the extended test

Read 2026-12-27 at 14:13 UTC by the integration's diagnosis (schema 34) with its extended test, attached to issue #815
as the run the maintainer asked for there. The second reading of the
[sixth unit](ihomemanager-ihomemanager-sv930-001-00-p023-anonymous-port503-summary.md), committed under its file name
with `-2`. **The first run of the feed-in readback with the switch first**, on any
[iHomeManager](../entities/device-ihomemanager.md). Source:
`device-diagnosis/results/ihomemanager/ihomemanager-ihomemanager-sv930-001-00-p023-anonymous-port503-2.json`.

| Reading | Register | Value |
| --- | --- | --- |
| connected devices / in fault | 8005 / 8006 | 2 / 0 |
| rated power / battery capacity | 8145 / 8147 | 10.0 kW / 12.8 kWh |
| EMS mode | 8024 | 1 (self-consumption) |
| feed-in limitation / limit / ratio | 8028 / 8029 / 8031 | 0x55 / 7.3 kW / 60.0 %, as five days before |
| VPP heartbeat | 8033 | 600 s |
| battery | 8163 | 10.0 %, idle |
| inverters / grid / load | 8155 / 8157 / 8159 | 0.12 / 1.09 / 1.21 kW |

## The capability test

One run, outcome 3 (checks skipped or inconclusive), nothing left changed: 8031 put back to 60.0 % and 8028 to 0x55,
each on the first attempt.

- **Ratio first: refused.** With 8028 at 0x55, the write of 1000 (100.0 %) to 8031 drew exception 0x04, as on every
  unit before.
- **Switch first: stored.** With 8028 written to 0xAA first, 8031 took 1000 and read back 1000, and 8028 read back
  0xAA. So 8031 is writable only while the limitation is on, and the order the maintainer suspected in #815 is the
  rule.
- The cap's effect was not tried: the house imported 1.1 kW and the battery stood at 10 %, outside the 20 to 90 % the
  battery-held variant needs. The forced charge and discharge, consented to, were not tried for the same reason.
- The active power limitation was not written: 8051 reads 0 and 8052 0x7FFF, so there is no safe value. The charger's
  mode readback was not consented to.

## What it does not settle

The question #815 opened: iSolarCloud shows a feed-in limit of 60 % as configured while 8028 reads off. This run found
8028 at 0x55 again and left it there. Whether the house's export is held at 6 kW with 8028 off, which would make 8028
a Modbus-side switch beside the app's own, still needs a day with export.
