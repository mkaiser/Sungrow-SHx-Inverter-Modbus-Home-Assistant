---
type: source
title: mkaiser-rapid-charge-2026-12-14.md
source_path: raw/mkaiser-rapid-charge-2026-12-14.md
ingested: '2026-12-14'
created: '2026-12-14'
tags:
  - mkaiser
  - vpp
  - heartbeat
  - isolarcloud
---

# The maintainer's SH10RT: iSolarCloud's rapid charge, read over Modbus

`.wiki/raw/mkaiser-rapid-charge-2026-12-14.md`: read only, at [mkaiser](../entities/installation-mkaiser.md) on
[P020](../entities/firmware-sapphire-h-b001-v000-p020.md), wired, while the owner set the app's *Schnellladung*
(rapid charge) to 50 % (the app: 5.30 kW) for 0.5 h; 620 registers against a baseline read half an hour before,
then every 10 s to the end. Asked by #808.

| Fact | Evidence |
| --- | --- |
| **The rapid charge is VPP with a charge command**: 13050 = 4, 13051 = 0xAA, [13052](../entities/register-13052.md) = 5300 | 18:29, against 0, 0xCC, 0 at 17:55 |
| **Under a heartbeat**: [13080](../entities/register-13080.md) counts down in VPP as in External EMS | 543 at 18:29:28, one per second |
| **The cloud tops it up to 600 every five minutes** while the charge lasts | 18:35:14, 18:40:15, 18:45:15, 18:50:12 |
| **33145-33148 copy it**: the countdown, the mode, the command, and the power in 0.01 kW (530) | every read of the run; 0, 0, 0xCC, 0 before and after |
| **It ends by letting the heartbeat run out**: no top-up after 18:50, and at 19:00:13 the inverter cleared 13050, 13051, 13052 and 33145-33148 itself | 600 s after the last top-up |
| The inverter woke from Standby to charge: 0x0008, 0x0020 at 18:30:24, then 0x4000 at 18:31:53 | 13000 |
| It charged at 4501 W, not 5300: this pack's ceiling, as in the 4500 W forced charge of 2026-11-07 | 13022, 18:31-18:50 |
| A rapid charge set on another site changed none of these registers | 17:47-17:56 |

So the app's rapid charge is the mechanism of [the External EMS charge](mkaiser-ems-charge-2026-12-14-summary.md)
in VPP: a charge command under a heartbeat the cloud keeps alive, which the inverter ends by itself within ten
minutes of the last top-up. 33148 is V1.1.17's "Charging/Discharging Power - Wide range"
([the protocol](hybrid-protocol-v1-1-17-summary.md)); 33145-33147 are unlisted.
