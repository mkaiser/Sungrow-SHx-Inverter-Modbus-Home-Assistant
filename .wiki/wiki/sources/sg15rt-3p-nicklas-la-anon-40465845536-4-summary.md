---
type: source
title: sg15rt-3p-nicklas-la-anon-40465845536-4.json
source_path: ../device-diagnosis/results/string_inverter/sg15rt-3p-nicklas-la-anon-40465845536-4.json
ingested: '2026-12-10'
created: '2026-12-10'
tags: [diagnosis, string-inverter, sg15rt, beryl-s, nicklas-la, winet]
---

# SG15RT, nicklas-la, fourth reading, on 0.1.67

Read 2026-12-08 at 20:45 UTC (schema 32) on 0.1.67, the `diagnosis` section of a Home Assistant diagnostics download posted to
issue #786 by nicklas-la ([comment](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/786#issuecomment-7530796787)), committed
unchanged. Source: `device-diagnosis/results/string_inverter/sg15rt-3p-nicklas-la-anon-40465845536-4.json`.
The download's recording is taken in as
[the recording](nicklas-la-sg15rt-recording-2026-12-08-summary.md); this page is the reading alone.

The same inverter, firmware and link (WiNet-S over LAN) as
[the third reading](sg15rt-3p-nicklas-la-anon-40465845536-3-summary.md).

- **Read after sunset**: work state 5120 (standby), every power, voltage and current 0.
- **Counters**: daily PV 2.9 kWh (5003), monthly 19.2 kWh (5128), lifetime 37657.5 kWh (5144), 11011 h running (input
  5006), 394 min today (5113).
- **Holding 5006 / 5007 / 5008 read 0xCF / `0xAA` / 110.0 %**, as in every reading before.
- **No capability test section, which says nothing**: an SG's download leaves its kept runs out
  ([the recording](nicklas-la-sg15rt-recording-2026-12-08-summary.md)).
