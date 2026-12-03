---
type: source
title: sg15rt-3p-nicklas-la-anon-40465845536-2.json
source_path: ../device-diagnosis/results/string_inverter/sg15rt-3p-nicklas-la-anon-40465845536-2.json
ingested: '2026-12-03'
created: '2026-12-03'
tags: [diagnosis, string-inverter, sg15rt, beryl-s, nicklas-la, winet]
---

# SG15RT, nicklas-la, second reading, after a recorded sunny day

Read 2026-12-03 at 15:02 UTC (schema 31), the `diagnosis` section of a Home Assistant diagnostics
download posted to issue #786 by nicklas-la, committed unchanged. Source:
`device-diagnosis/results/string_inverter/sg15rt-3p-nicklas-la-anon-40465845536-2.json`. The same
download carries a day's recording, taken in as
[the recording](nicklas-la-sg15rt-recording-2026-12-03-summary.md); this page is the reading alone.

The same inverter, firmware and link as [the first reading](sg15rt-3p-nicklas-la-anon-40465845536-summary.md).
This time the owner answered *WiNet-S over LAN* rather than *direct LAN*, which the first reading's
mDNS answer had already shown to be the WiNet-S's address.

- **Read after sunset**: work state 5120 (standby), every power, voltage, current and the grid
  frequency 0, as in the first reading.
- **Counters moved**: daily PV 3.3 kWh (5003), monthly 5.9 kWh (5128), lifetime 37644.2 kWh (5144),
  10981 h running (5006 input), 383 min today (5113).
- **Holding 5007 / 5008 read `0xAA` / 110.0 % again**, and 5006 (Start/Stop) 0xCF.
- The register dump answers the same blocks as before; between the two readings only the clock
  (holding 5001-5005) and counters changed.
