---
type: query
title: "Does the battery level fall while charging near empty?"
tags: [battery, soc, plausibility, open]
created: '2026-11-29'
query: "Why did firetribe's SBR096 level fall 11 to 5 % and 5 to 0 % while 1 kWh went into it?"
results_count: 1
---

# Does the battery level fall while charging near empty?

**Open.** At [firetribe](../entities/installation-firetribe.md), the plausibility check *battery level follows its
power* recorded twice, between 2026-11-25 and 2026-11-28, that 1.0 kWh went into the battery while its level fell,
from 11 to 5 % and from 5 to 0 %
([third reading](../sources/sh60rt-v112-b001v000p023-3p-firetribe-anon-56336064800-battery-sbr096-meter-direct-lan-3-summary.md)).
Every other check there matched.

- **Not the sign.** The check integrates 5214 as positive while discharging
  (`src/sungrow_modbus/capability_test/plausibility_relations.py`, `SocDirection`), and the same document's forced charge read
  +1248 W of charge for a 1250 W command.
- **A guess:** the BMS recalibrating its level near empty, where an SBR096 held around 5-11 % for days. Not evidence.

What would answer it: the battery power and level through such a fall, in a recording, or a second house with the
same pattern.
