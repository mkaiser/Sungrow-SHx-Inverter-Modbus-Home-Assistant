---
type: source
title: mkaiser-ems-charge-2026-12-14.md
source_path: ../raw/mkaiser-ems-charge-2026-12-14.md
ingested: '2026-12-14'
created: '2026-12-14'
tags:
  - mkaiser
  - ems
  - heartbeat
  - forced-charging
---

# The maintainer's SH10RT: a charge under External EMS, ended by the heartbeat

`.wiki/raw/mkaiser-ems-charge-2026-12-14.md`: one write test at [mkaiser](../entities/installation-mkaiser.md), on
[P020](../entities/firmware-sapphire-h-b001-v000-p020.md), wired, from a one-off script, with the owner's leave;
asked by T-190 (Timed rapid charge), #808.

| Fact | Evidence |
| --- | --- |
| **External EMS obeys a charge command at a set power**: 13052 = 1000, 13051 = 0xAA, 13050 = 3 charged the pack at 1000 W (13022 = 1000, 5214 = -1000) for 3 minutes | the run, 13:56:55-13:59:47 |
| **13080 takes 900** and counts down once a second from it | 900, 895, ... 784 |
| **A shorter word takes over**: 60 written mid-run, counted down from there | 13:58:51 |
| **At 0 the inverter ends the charge itself**: 13050 back to 0, and **13051 to 0xCC and 13052 to 0** | 13:59:52; the restore had nothing to write |
| 5214 is negative while the pack charges, on this inverter | every read of the run |

What it settles is on [register 13080](../entities/register-13080.md): a one-off charge the inverter ends by itself.
