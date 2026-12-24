---
type: source
title: mkaiser-global-mpp-scan-2026-12-24.md
source_path: raw/mkaiser-global-mpp-scan-2026-12-24.md
ingested: '2026-12-24'
created: '2026-12-24'
tags: [mkaiser, sapphire-h-b001-v000-p020, mpp-scan, register-30230, writes]
---

# The maintainer's SH10RT: the global MPP scan, 30230

`.wiki/raw/mkaiser-global-mpp-scan-2026-12-24.md`: two hand writes and one run of the capability test's new check at
[mkaiser](../entities/installation-mkaiser.md), on [P020](../entities/firmware-sapphire-h-b001-v000-p020.md), over the
cable, with the owner's leave, for #819; about 220 W of PV.

| Fact | Evidence |
| --- | --- |
| **30230 reads 0x55** before any write | four reads over 3 s, 10:21 CET |
| **0xAA is taken**: the write is echoed | function 6, `06 7615 00aa`, twice |
| **It starts a global MPP scan** | sampled every 0.2 s: within 0.4-1.6 s of the write MPPT1 swept 358-518 V and MPPT2 277-518 V, total DC read 0 W twice, both settled 1.6 s after |
| **The inverter writes 0x55 back itself** | 0x55 at 7 s and every read after; 0xAA never read |
| **The capability test's *global MPP scan* check confirms it** | MPPT2 from 481 V to 369 V after 0xAA, 110 V outside its range |

Page: [register 30230](../entities/register-30230.md).
