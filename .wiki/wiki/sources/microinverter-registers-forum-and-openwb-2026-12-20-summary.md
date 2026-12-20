---
type: source
title: microinverter-registers-forum-and-openwb-2026-12-20.md
source_path: raw/microinverter-registers-forum-and-openwb-2026-12-20.md
ingested: '2026-12-20'
created: '2026-12-20'
tags: [s1600s, microinverter, registers, unmeasured]
---

# Microinverter registers from a forum thread and openWB

`raw/microinverter-registers-forum-and-openwb-2026-12-20.md` holds what owners of the S800S and
[S1600S](../entities/device-s1600s.md) found by trying, and the one register openWB reads.

| Fact | Value |
| --- | --- |
| Evidence | owners' posts; no diagnosis |
| Agrees with [the S1600S list](s1600s-registers-pvsonnenfreund-2026-10-24-summary.md) | 5333-5336, 5644 and 5646, on the S800S |
| Holding registers | 32214 AC power (apparent, by one comparison with the app), 32230 temperature, 32223 insulation (two owners disagree) |
| Port 502 | a switch in the app's local access |
| Mesh | a unit that leaves the WLAN for the mesh no longer answers Modbus |
| Not found | an official list, a daily yield, a MAC prefix, a host name, an mDNS record, what 5000 and 4990 answer |
