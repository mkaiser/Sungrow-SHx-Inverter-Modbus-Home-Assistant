---
type: source
title: mkaiser-ems-heartbeat-check-2026-12-18.md
source_path: raw/mkaiser-ems-heartbeat-check-2026-12-18.md
ingested: '2026-12-18'
created: '2026-12-18'
tags: [mkaiser, sapphire-h-b001-v000-p020, ems, register-13080, register-13017, capability-test, writes]
---

# The maintainer's SH10RT: the heartbeat check, after an 11-minute wake

`.wiki/raw/mkaiser-ems-heartbeat-check-2026-12-18.md`: the capability test with `--ems-heartbeat` at
[mkaiser](../entities/installation-mkaiser.md), on [P020](../entities/firmware-sapphire-h-b001-v000-p020.md), over the cable,
at night with the battery at 0 %.

| Fact | Evidence |
| --- | --- |
| **The check agrees with the one-off runs on P020** | 40 written: 0 W, 1249 W, 0 W; over 40 to 42 s after the write, 13050 back to 0 by itself |
| **13017 can take 11 minutes to wake an inverter** | `0xAA` held throughout, Starting after 664 s, Running after 749 s; 121-123 s to Starting on three earlier nights |
| A wait of 600 s missed it | the first try gave up at 602 s; the owner heard the inverter start after that |
| Everything put back | every setting read back at its original value |

What it changes is on [register 13080](../entities/register-13080.md) and [register 13017](../entities/register-13017.md).
