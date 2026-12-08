---
type: source
title: mkaiser-ems-heartbeat-2026-12-08.md
source_path: raw/mkaiser-ems-heartbeat-2026-12-08.md
ingested: '2026-12-08'
created: '2026-12-08'
tags: [mkaiser, sapphire-h-b001-v000-p020, ems, register-13080, writes]
---

# The maintainer's SH10RT: the External EMS heartbeat, 13080

`.wiki/raw/mkaiser-ems-heartbeat-2026-12-08.md`: a read and two write tests at
[mkaiser](../entities/installation-mkaiser.md), on [P020](../entities/firmware-sapphire-h-b001-v000-p020.md),
wired, from one-off scripts, with the owner's leave; asked by T-035 (Register 13080 meaning) and
the fallback from External EMS an SH10T owner reports.

| Fact | Evidence |
| --- | --- |
| **In self-consumption 13080 reads 0** | seven reads over 60 s, EMS mode 0 |
| **There it takes a write and does not hold it** | 60 written, accepted, 0 five seconds later and for 90 s |
| **Entering External EMS starts it at 20 s** | 13050 written 3; 3 s later 13080 = 17, 13000 = 0x4000 |
| **A written word restarts it, and it counts down once a second** | 60 written: 55, 50, ... 5, read every 5 s |
| **At 0 the inverter leaves External EMS itself** | ~61 s after the write 13050 = 0 and 13080 = 0, nothing having written 13050; 13000 back to 0x0040 5 s later |
| External EMS with no command moved nothing | 13051 stayed 0xCC, the battery 0 W |

What it settles is on [register 13080](../entities/register-13080.md).
