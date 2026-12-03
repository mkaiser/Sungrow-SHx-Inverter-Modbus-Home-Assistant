---
type: source
title: mkaiser-block-writes-2026-12-03.md
source_path: raw/mkaiser-block-writes-2026-12-03.md
ingested: '2026-12-03'
created: '2026-12-03'
tags: [mkaiser, sapphire-h-b001-v000-p020, forced-charging, discharge-schedule, writes]
---

# The maintainer's SH10RT: block writes (0x10) to the schedules

`.wiki/raw/mkaiser-block-writes-2026-12-03.md`: eight writes at [mkaiser](../entities/installation-mkaiser.md),
on [P020](../entities/firmware-sapphire-h-b001-v000-p020.md), wired, from a script in the dev
container, with the forced-charging schedule off throughout; asked for T-155 (Forced-charging
schedule gate), as the baseline for the SH-T, where 0x06 to [33209](../entities/register-33209.md)
is refused.

| Fact | Evidence |
| --- | --- |
| **0x10 is taken on both schedules** | 33209 alone, 33208-33214, 33208-33219 and 33151-33158, each written its own words: taken, nothing changed |
| **A block of new words is stored** | 33210-33214 set to 02:00-02:30, 10 %: taken, read back, put back |
| **A refused block is taken in part** | 33210-33213 with minute 60 second: refused with 0x04, and 33210 stored anyway |
| **33209 takes 0 by either function** | 0x10 and 0x06 each took 0 (weekdays), put back to 1 |
| **The house was left as found** | every changed word written back by 0x06 and read back; the final read equals the snapshot |

A first run wrote nothing: every second request on one connection was closed unanswered, so the
script opened a connection per request.
