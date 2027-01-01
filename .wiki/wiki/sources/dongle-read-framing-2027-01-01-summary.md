---
type: source
title: dongle-read-framing-2027-01-01.md
source_path: raw/dongle-read-framing-2027-01-01.md
ingested: '2027-01-01'
created: '2027-01-01'
tags:
  - winet-s
  - capability-test
  - gerd
  - mkaiser
---

# The single and block comparison with a cable beside it, 2027-01-01

[gerd](../entities/installation-gerd.md) (P022) over the cable and through the [WiNet-S](../entities/device-winet-s.md), then
[mkaiser](../entities/installation-mkaiser.md)'s SH10RT (P020) on its LAN port as the control. Read only, with the
comparison 1.2.0b1 ships (`src/sungrow_modbus/read_framing.py`). Source: `raw/dongle-read-framing-2027-01-01.md`.

- **Over a cable no single read differs from its block**: 487 of 487 at both houses. So the difference is the dongle's.
- **Through the WiNet-S eight words read 0 alone, and the cable holds the block's word at each**: 31216, 31222, 31226,
  31227, 33042, 33050, 33546, 33548. The same eight, with the same words, as on
  [2026-12-19](dongle-read-framing-2026-12-19-summary.md). Every block read through the dongle matched the cable but for
  the clock and 5038, which moves.
- **`differs` can name a value that moves**: 5038 went 1325, 1326, 1325, 1326 between four reads.
- **The 180 s budget was too short here**: 474 of 487 words, through the dongle behind a proxy; the section said so. The
  13 left out held two of the eight.
- On a link a download kept busy, single reads timed out and the comparison ended after 48 words: no measurement.
- Not measured: a WiNet-S2.
