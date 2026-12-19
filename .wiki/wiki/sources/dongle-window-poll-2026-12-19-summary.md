---
type: source
title: dongle-window-poll-2026-12-19.md
source_path: raw/dongle-window-poll-2026-12-19.md
ingested: '2026-12-19'
created: '2026-12-19'
tags: [winet-s, bar12, forced-charging, polling]
---

# The forced-charging block through a WiNet-S, read from 33207

[bar12](../entities/installation-bar12.md) on P023, read only, cable beside [WiNet-S](../entities/device-winet-s.md).
Source: `raw/dongle-window-poll-2026-12-19.md`.

- **33207 x13 through the dongle is the cable's**, window 13:25-13:50 at 59 % included; 33208 x12, minutes apart, has
  the window as zeros.
- **Every other holding block the poll reads agreed**, so only this one started on a register the dongle answers itself.
- A new Home Assistant entry at the WiNet-S shows the window as the inverter holds it.
- 33207 answers in every diagnosis whose dump answers 33208, so the earlier start loses no block there.
