---
type: source
title: ac22e01-maximo101-anon-93060401442-wallbox-tls.json
source_path: ../device-diagnosis/results/wallbox/ac22e01-maximo101-anon-93060401442-wallbox-tls.json
ingested: '2026-12-22'
created: '2026-12-22'
tags:
  - diagnosis
  - wallbox
  - ac22e-01
  - maximo101
  - ihomemanager
---

# AC22E-01, Maximo101, over TLS on port 516

Read 2026-12-21 at 22:42 UTC by a Home Assistant diagnostics download on 0.1.87 (schema 34), posted by Maximo101 to issue #786
(comment 7929371173), hand-trimmed like the others; its `data.diagnosis` section committed unchanged. Source:
`device-diagnosis/results/wallbox/ac22e01-maximo101-anon-93060401442-wallbox-tls.json`.

**The [wallbox](../entities/device-wallbox.md) that [read nothing](maximo101-ac22e01-empty-download-2026-12-21-summary.md) on
0.1.75 is read in full**: 178 input and 121 holding words, none without an answer, unit 248, Modbus inside TLS. The owner
explains the empty one: their own Sungrow integration polled the wallbox beside this one then; this time it was off.

| Reading | Register | Value |
| --- | --- | --- |
| model / type code | 21216 / 21224 | AC22E-01 / `0x3F80`, three phase |
| firmware | 21226 | `LE-01.1E1.001.101.50` |
| rated current / power limit | 21263 / 21313 | 32 A / 22.0 kW |
| status | 21317 | 6, completed |
| session | 21310, 21318, 21320 | 414 Wh, 22:35:51 to 22:39:30 UTC |
| lifetime energy | 21300 | 185,372 Wh |
| available / output current setting | 21322 / 21203 | 16.1 A / 0.0 A |
| start mode / power control allowed | 21314 / 21316 | 1 / 1 |

- **The session ended three minutes before the read, with status 6 on both sides**: the
  [iHomeManager](../entities/device-ihomemanager.md), read a minute earlier, reports charger status 6 too
  ([its reading](ihomemanager-ihomemanager-sv930-001-00-p023-maximo101-port503-summary.md)). The owner says the iHomeManager
  manages this wallbox.
- No plausibility check was settled: no car drew power during the eight observations.
- mDNS again names `PowerCore-instance` on port 80, the iHomeManager's web service, beside this wallbox's own record.
