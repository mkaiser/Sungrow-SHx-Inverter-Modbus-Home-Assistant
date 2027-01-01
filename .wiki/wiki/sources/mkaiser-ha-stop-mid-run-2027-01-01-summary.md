---
type: source
title: mkaiser-ha-stop-mid-run-2027-01-01.md
source_path: raw/mkaiser-ha-stop-mid-run-2027-01-01.md
ingested: '2027-01-01'
created: '2027-01-01'
tags: [capability-test, restore, sh10rt, sapphire-h-b001-v000-p020, mkaiser, write]
---

# Home Assistant stopped mid part B, mkaiser, 2027-01-01

`.wiki/raw/mkaiser-ha-stop-mid-run-2027-01-01.md` records two stops of Home Assistant itself
(SIGTERM) during a [capability test](../concepts/capability-test.md), at
[mkaiser](../entities/installation-mkaiser.md)'s [SH10RT](../entities/device-sh-rt.md) on
[P020](../entities/firmware-sapphire-h-b001-v000-p020.md) over the cable, each 12 s into the
forced charge at 1250 W. Between them the engine was changed so that a check's waits end on a stop.

| Claim | Evidence | Status |
| --- | --- | --- |
| A check's watch that runs on after the stop uses up core's 20 s, and nothing goes back | "Timed out waiting for shutdown jobs", then every undo "connection is closed"; 13050, 13051 and 13052 still at the charge, the battery charging 1250 W | one run |
| The snapshot survives, and the next start raises [the repair](../concepts/capability-test-restore.md) | 12 registers named with their values | one run |
| The repair puts everything back | 4.6 s; all 487 holding words as before but the clock | one run |
| With the watch ending on the stop, everything is back before the link closes | process over 2.8 s after the signal, no snapshot left, all words as before but the clock and 5038 | one run |

5038 went from 203 to 204 between the two reads; the test never writes it.
