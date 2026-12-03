---
type: source
title: sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-3.json
source_path: ../device-diagnosis/results/inverter/sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-3.json
ingested: '2026-12-03'
created: '2026-12-03'
tags:
  - diagnosis
  - sh15t
  - pearl-h-b000-v000-p067
  - mike-grant
  - winet
  - discharge-schedule
---

# SH15T, B000.V000.P067, Mike Grant, third reading: the discharge window moved again

Read 2026-12-03 at 07:15 UTC from Home Assistant (schema 31), read only, posted to issue #786 with a
screenshot of the app. Source:
`device-diagnosis/results/inverter/sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-3.json`.
The same house, firmware and dongle as [the second reading](sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-2-summary.md),
six minutes earlier, which carries the comparison with the first.

The owner moved *Allow discharging* to 02:00-03:00 and left forced charging at 03:00-03:30, 20 %.
Against the second reading, only the discharge window's hours changed: 33151 and 33153 read 2 and 3,
and 33180 and 33182 the same. 33208-33214, 13100 and the rest of the settings read as before.

**Delay:** the app confirmed the change, and a reading taken soon after still held 01:00-02:00; this
one, about three minutes after the confirmation, held the new window (the owner, #786). An app change
reaches the inverter in minutes, not at once.

**23:59, not 24:00:** before the owner touched it, both discharge windows here read 00:00-23:59
([the first reading](sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-summary.md)),
and so did biergitkraft's SH10T on P038
([that diagnosis](sh10t-b001v001p038-3p-biergitkraft-anon-38431301666-battery-sbh100-winet-lan-summary.md));
in every other committed diagnosis that dumps them, window 1 ends at 24:00. The owner remembers the app's
default as 00:00-23:45.
