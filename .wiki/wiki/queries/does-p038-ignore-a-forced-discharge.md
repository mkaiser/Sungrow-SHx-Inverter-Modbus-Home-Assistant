---
type: query
title: "Does P038 ignore a forced discharge?"
tags: [sh-t, pearl-h-b001-v001-p038, forced-discharge, winet-s, open]
created: '2026-12-08'
query: "Does an SH10T on PEARL-H_B001.V001.P038 discharge when forced, or did the WiNet-S2 keep the command from it?"
results_count: 1
---

# Does P038 ignore a forced discharge?

**Open.** At [BiergitKraft](../entities/installation-biergitkraft.md)'s SH10T, through a
[WiNet-S](../entities/device-winet-s.md)2, the capability test's forced discharge did not act
in either run that measured it with the current check
([the diagnosis](../sources/sh10t-b001v001p038-3p-biergitkraft-anon-38431301666-battery-sbh100-winet-lan-2-summary.md)):

| Run | SoC | PV | Before | During 1250 W discharge | After |
| --- | --- | --- | --- | --- | --- |
| 15, 2026-12-02 09:13 | 21.8 % | 2331 W | charging 2299 W | charging 2299 W | charging 2442 W |
| 19, 2026-12-02 11:06 | 100 % (read) | 46 W | 0 W | 2 W charging | 0 W |

Run 19's SoC of 100 % and battery ceiling of 15000 W read like a dongle's placeholders, two hours
after 21.8 %, so it is weak evidence. Run 15 is not: the command was written (its restore needed
one attempt, so the word had moved) and the battery kept charging from PV.

The [backup reserve](../entities/register-13100.md), which stops a forced discharge elsewhere, does not explain it:
backup mode was off and the reserve 5 %.

Against it, on the same firmware and dongle: the forced charge acted (1250 W for 1250 W, run 6), so
EMS mode 2 and the command register were forwarded then. Elsewhere the forced discharge acted on
the SH-T's [P067](../entities/firmware-pearl-h-b000-v000-p067.md) and
[P071](../entities/firmware-pearl-h-b000-v000-p071.md) through a dongle
([SH-T](../entities/device-sh-t.md)).

What would answer it: another forced discharge on P038 with the battery well above its floor and
little PV, by the capability test or by hand, watching battery power for a minute.
