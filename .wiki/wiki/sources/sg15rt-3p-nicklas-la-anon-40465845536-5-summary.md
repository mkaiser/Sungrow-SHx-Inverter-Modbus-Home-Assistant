---
type: source
title: sg15rt-3p-nicklas-la-anon-40465845536-5.json
source_path: ../device-diagnosis/results/string_inverter/sg15rt-3p-nicklas-la-anon-40465845536-5.json
ingested: '2026-12-10'
created: '2026-12-10'
tags: [diagnosis, string-inverter, sg15rt, beryl-s, nicklas-la, winet]
---

# SG15RT, nicklas-la, fifth reading, on 0.1.68

Read 2026-12-09 at 07:40 UTC (schema 32) on 0.1.68, the `diagnosis` section of a Home Assistant diagnostics download posted to
issue #786 by nicklas-la ([comment](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/786#issuecomment-7544137409)), committed
unchanged. Source: `device-diagnosis/results/string_inverter/sg15rt-3p-nicklas-la-anon-40465845536-5.json`.
The download's recording is taken in as
[the recording](nicklas-la-sg15rt-recording-2026-12-08-summary.md); this page is the reading alone.

The same inverter, firmware and link (WiNet-S over LAN) as
[the third reading](sg15rt-3p-nicklas-la-anon-40465845536-3-summary.md).

- **Read four minutes after the inverter started feeding in**: work state run, 83 W AC against 82 W DC, power factor
  1.0, bus voltage 660.4 V. MPPT1 302.6 V at 0.0 A, MPPT2 463.2 V at 0.2 A; MPPT3 to MPPT12 read 0.
- **Counters**: daily PV 0.0 kWh, lifetime 37657.5 kWh (5144), 5 min today (5113).
- **Holding 5006 / 5007 / 5008 read 0xCF / `0xAA` / 110.0 %**, as in every reading before.
- **No capability test section, which says nothing**: an SG's download leaves its kept runs out
  ([the recording](nicklas-la-sg15rt-recording-2026-12-08-summary.md)).
