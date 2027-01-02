---
type: source
title: sh60rt-v112-3p-wr2-anon-616712-battery-none-direct-lan-2.json
source_path: ../device-diagnosis/results/inverter/sh60rt-v112-3p-wr2-anon-616712-battery-none-direct-lan-2.json
ingested: '2027-01-02'
created: '2027-01-02'
tags:
  - diagnosis
  - sh60rt-v112
  - sapphire-h-01011-51-08
  - proxy
  - cluster
---

# SH6.0RT-V112 client on 01011.51.08, Stefan, second reading: stamped simulated, and no PV

Home Assistant's diagnosis on 1.1.0 (schema 35), read 2027-01-02 at 06:52 UTC, with one extended run. Posted as #845
by drsamasrd; the reporter is `WR2`, the client of [Stefan](../entities/installation-stefan.md)'s pair. Source:
`device-diagnosis/results/inverter/sh60rt-v112-3p-wr2-anon-616712-battery-none-direct-lan-2.json`. The same inverter
as [the first reading](sh60rt-v112-3p-wr2-anon-616712-battery-none-direct-lan-summary.md).

- **The run is stamped simulated**, for the reason [the host's](sh60rt-v112-3p-wr1-anon-722345-battery-sbr128-meter-direct-lan-summary.md)
  is, and ended in outcome 2: before sunrise, no PV to test with.
- Cluster slave (33500 = 0xAA, 33501 = 161), no battery, feed-in limitation off at 7400 W.
