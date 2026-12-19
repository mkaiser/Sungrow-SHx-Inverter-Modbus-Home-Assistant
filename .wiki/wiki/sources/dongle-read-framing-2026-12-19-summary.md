---
type: source
title: dongle-read-framing-2026-12-19.md
source_path: raw/dongle-read-framing-2026-12-19.md
ingested: '2026-12-19'
created: '2026-12-19'
tags:
  - winet-s
  - capability-test
  - restore
  - bar12
  - gerd
---

# A WiNet-S answers by the read's first register, 2026-12-19

[bar12](../entities/installation-bar12.md) (P023) and [gerd](../entities/installation-gerd.md) (P022), read only, cable
beside [WiNet-S](../entities/device-winet-s.md). Source: `raw/dongle-read-framing-2026-12-19.md`.

- **The dump's blocks through the dongle held the cable's word** at all 487 holding addresses at both houses, but for
  one moving measurement at gerd.
- **Reads of one register were wrong at 18 addresses at bar12 and 8 at gerd**, among them the charge window
  33210-33214, 13080 and 31204 at bar12. A wrong word is often 0 where the cable reads 0xFFFF, not always.
- **The first register decides, not the length.** So the dongle keeps a copy of the registers it tracks and passes other
  reads on; that reading is an inference, the table is the measurement.
- The [capability test](../concepts/capability-test-restore.md) reads both ways and leaves out what differs.
- **No sign of it behind a WiNet-S2 so far**: in 20 diagnoses through one (`WINET-SV300`), the polled settings equal the
  same document's dump, a set charge window at [Mike Grant's](../entities/installation-mike-grant.md) included; only a
  live charge power differs. None had a cable beside it.
- Not measured: a WiNet-S2 beside a cable, input registers, a block read straight after a write.
