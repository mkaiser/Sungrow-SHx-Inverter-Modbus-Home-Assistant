---
type: source
title: dongle-read-framing-2026-12-31.md
source_path: raw/dongle-read-framing-2026-12-31.md
ingested: '2026-12-31'
created: '2026-12-31'
tags:
  - winet-s
  - capability-test
  - bar12
---

# The diagnosis compares single and block reads, 2026-12-31

[bar12](../entities/installation-bar12.md) (P023) through its [WiNet-S](../entities/device-winet-s.md), read only, no cable
beside it. Source: `raw/dongle-read-framing-2026-12-31.md`. The first run of the diagnosis's `read_framing` section
(`src/sungrow_modbus/read_framing.py`) on hardware.

- **Nine of 487 holding words differ, the same nine twice**, each 0 alone: 31216, 31222, 31226, 31227, 33042, 33050, 33541,
  33542, 33545. All nine differed on [2026-12-19](dongle-read-framing-2026-12-19-summary.md) too, with the same words.
- **The other nine of that day's eighteen agree now**, the charge window 33210-33214, 13080 and 31204 among them. The block
  words are the cable's of 2026-12-19; the single reads changed. So the dongle's copy of some registers goes stale and is
  refreshed, while others read 0 on both days.
- **An empty or short list is a moment, not a clearance**: a register that agrees in one diagnosis can differ in another.
- The comparison took 84 s over a VPN; the whole diagnosis 8 min 35 s.
- Not measured: the cable at the same time, a WiNet-S2, what refreshed the nine.
