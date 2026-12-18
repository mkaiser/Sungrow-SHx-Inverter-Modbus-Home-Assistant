---
type: source
title: bar12-ems-heartbeat-2026-12-18.md
source_path: raw/bar12-ems-heartbeat-2026-12-18.md
ingested: '2026-12-18'
created: '2026-12-18'
tags: [bar12, sapphire-h-b001-v000-p023, ems, register-13080, register-13017, capability-test, writes]
---

# bar12's SH10RT-20: the heartbeat check's first run

`.wiki/raw/bar12-ems-heartbeat-2026-12-18.md`: the capability test with `--ems-heartbeat` at
[bar12](../entities/installation-bar12.md), on [P023](../entities/firmware-sapphire-h-b001-v000-p023.md), over the cable,
at night with the battery at 0 %.

| Fact | Evidence |
| --- | --- |
| **13080 ends a charge on P023** | 40 written under External EMS: 0 W, 1250 W, 0 W; the charge over 40 to 42 s after the write, 13050 back to 0 by itself |
| 13017 woke it from low-SoC Standby | Starting after 123 s, Running after 210 s, Standby 15 s after `0x55` |
| In Standby the test refuses | exit 2, nothing written |
| Everything put back | every setting read back at its original value |

It is the evidence for `Capability.EMS_HEARTBEAT_CONTROL` on P023 ([register 13080](../entities/register-13080.md)).
