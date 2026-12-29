---
type: source
title: mkaiser-inverter-clock-2026-12-29.md
source_path: raw/mkaiser-inverter-clock-2026-12-29.md
ingested: '2026-12-29'
created: '2026-12-29'
tags: [capability-test, clock, sh10rt, sapphire-h-b001-v000-p020, mkaiser, write]
---

# The inverter's clock set and set back, mkaiser, 2026-12-29

`.wiki/raw/mkaiser-inverter-clock-2026-12-29.md` records the first watched write to
[registers 5000-5005](../entities/register-5000-to-5005.md), by the [capability test](../concepts/capability-test.md)'s
*inverter clock* check run alone at [mkaiser](../entities/installation-mkaiser.md)'s [SH10RT](../entities/device-sh-rt.md) on
[P020](../entities/firmware-sapphire-h-b001-v000-p020.md) over the cable.

| Claim | Evidence | Status |
| --- | --- | --- |
| The six registers set the clock in one write | written 60 s ahead, read 59.4 s ahead | one run |
| The clock runs on from the written time | still ahead by it 12 s later | one run |
| [Its offset](../concepts/capability-test-restore.md) brings it back | 3599.7 s from UTC before, 3599.6 s after, 3599.57 s half a minute later | one run |

Not tried: other firmware, an SG, a WiNet-S, and the *Set clock to Home Assistant time* button itself.
