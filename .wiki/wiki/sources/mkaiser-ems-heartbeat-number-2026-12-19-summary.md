---
type: source
title: mkaiser-ems-heartbeat-number-2026-12-19.md
source_path: raw/mkaiser-ems-heartbeat-number-2026-12-19.md
ingested: '2026-12-19'
created: '2026-12-19'
tags: [mkaiser, sapphire-h-b001-v000-p020, ems, register-13080, writes]
---

# mkaiser's SH10RT: the heartbeat set from Home Assistant

`.wiki/raw/mkaiser-ems-heartbeat-number-2026-12-19.md`: the number *External EMS heartbeat* on
[mkaiser's SH10RT](../entities/installation-mkaiser.md), [P020](../entities/firmware-sapphire-h-b001-v000-p020.md),
over the cable.

| Fact | Evidence |
| --- | --- |
| **The number works end to end** | 60 held a 1500 W charge under External EMS; 40, written 31 s later, restarted the countdown |
| **The inverter ends the charge** | still 1500 W 39 s after the last write; at 41 s mode, command and power were cleared by the inverter |
| Outside External EMS it is refused | the action fails with the message naming the EMS mode entity |
| Everything as before | 487 holding words compared over the cable; only the clock moved |

What the countdown does: [register 13080](../entities/register-13080.md).
