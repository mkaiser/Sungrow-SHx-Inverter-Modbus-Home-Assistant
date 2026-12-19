---
type: source
title: gerd-ems-heartbeat-2026-12-19.md
source_path: raw/gerd-ems-heartbeat-2026-12-19.md
ingested: '2026-12-19'
created: '2026-12-19'
tags: [gerd, sapphire-h-b001-v000-p022, ems, register-13080, capability-test, writes]
---

# gerd's SH8.0RT-V112: the heartbeat check on P022

`.wiki/raw/gerd-ems-heartbeat-2026-12-19.md`: the capability test with `--ems-heartbeat` at
[gerd](../entities/installation-gerd.md), on [P022](../entities/firmware-sapphire-h-b001-v000-p022.md), over the cable,
in daylight.

| Fact | Evidence |
| --- | --- |
| **13080 ends a charge on P022** | 40 written under External EMS: 404 W, 1250 W, 0 W; the charge over 38 to 40 s after the write, 13050 back to 0 by itself |
| The forced charge and discharge settled nothing here | one write timed out beside a polling Home Assistant; the discharge swung by 261 W |
| Everything put back | 487 holding words compared over the cable; only the clock and 5038 moved |

It is the evidence for `Capability.EMS_HEARTBEAT_CONTROL` on P022 ([register 13080](../entities/register-13080.md)).
