---
type: source
title: global-mpp-scan-sites-2026-12-24.md
source_path: raw/global-mpp-scan-sites-2026-12-24.md
ingested: '2026-12-24'
created: '2026-12-24'
tags: [bar12, fwitten, gerd, sapphire-h-b001-v000-p022, sapphire-h-b001-v000-p023, mpp-scan, register-30230, writes, winet-s]
---

# The global MPP scan at bar12, fwitten and gerd

`.wiki/raw/global-mpp-scan-sites-2026-12-24.md`: one hand write of 0xAA to 30230 on each of four inverters at
[bar12](../entities/installation-bar12.md), [fwitten](../entities/installation-fwitten.md) and
[gerd](../entities/installation-gerd.md), with the owners' leave, for #819; 500-650 W of PV, each owner's Home
Assistant polling. Each inverter proven by its stand-in first.

| Fact | Evidence |
| --- | --- |
| **30230 reads 0x55** on [P022](../entities/firmware-sapphire-h-b001-v000-p022.md) and [P023](../entities/firmware-sapphire-h-b001-v000-p023.md) | all four inverters over the cable, and bar12's through its [WiNet-S](../entities/device-winet-s.md) |
| **0xAA starts a scan on P023** | bar12's SH10RT-20, fwitten's master and fwitten's slave (unit 2): both trackers swept, DC power read 0 W, back at full PV within 1.4-1.9 s |
| **0xAA starts a scan on P022** | gerd's SH8.0RT-V112 through the owner's modbus-proxy: MPPT1 466-652 V, MPPT2 398-511 V, back within 2.2 s |
| **Through a WiNet-S the write is taken and the sweep is visible** | bar12: MPPT1 down to 298 V, DC 0 W for about 0.7 s, the dongle's cache refreshing within 0.25-0.5 s |
| **The inverter writes 0x55 back itself and stays Running** | 30230 0x55 and 13000 0x0040 ten seconds after every write |

Page: [register 30230](../entities/register-30230.md).
