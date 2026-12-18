---
type: query
title: "Does the site import limit hold during a forced charge on an SH-RT?"
tags: [register-32998, import-limit, sh-rt, forced-charge, cluster, open]
created: '2026-11-07'
query: "Does register 32998 cap grid import while an SH-RT force-charges its battery, and does it depend on how the charge is commanded?"
results_count: 12
---

# Does the site import limit hold during a forced charge on an SH-RT?

**Open, narrowed to clusters.** On an [SH10RS](../entities/device-sh-rs.md) [register 32998](../entities/register-32998.md)
held a meter-measured import cap
([discussion #546](../sources/discussion-546-site-import-power-limit-summary.md)). On
[mkaiser](../entities/installation-mkaiser.md)'s SH10RT on
[P020](../entities/firmware-sapphire-h-b001-v000-p020.md) it **holds during a forced charge**
commanded through 13050 and 13051: 1978 W of import against a 2.00 kW cap, the charge cut from
4500 W to ~1500 W ([the run](../sources/mkaiser-import-limit-2026-11-07-summary.md)). With PV it
caps grid import alone. At 1 (0.01 kW) the forced charge drew only on PV
([the PV run](../sources/mkaiser-import-limit-pv-2026-11-07-summary.md)), and the capability test's
check confirmed it ([the engine run](../sources/mkaiser-import-limit-engine-2026-11-07-summary.md)). At [ulfben](../entities/installation-ulfben.md)'s [SH10RT-V112](../entities/device-sh-rt.md) the
battery force-charged at full power whatever it was set to, by the owner's report, and the capability
test has since measured the cap ignored there (below).

Not known: whether the SH10RS test included a forced charge, or only household load.

P023 does not differ: at [bar12](../entities/installation-bar12.md)'s SH10RT-20 a 1.00 kW cap held
a 1250 W forced charge to ~950 W of import, over the cable and written through a WiNet-S
([the bar12 runs](../sources/bar12-import-limit-2026-11-07-summary.md)). So neither the
firmware nor the dongle explains the report.

**And the model does not either.** At [peter-sm](../entities/installation-peter-sm.md) the cap held
twice on an **SH10RT-V112** on P023, ulfben's model, over the cable with the charge commanded
through 13050 and 13051: 800 W against 1438 W of import, and 1730 W against 2359 W, each returning
when the cap came off
([the twenty-first](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-19-summary.md)
and [twenty-second readings](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-20-summary.md)).
That left how ulfben's charge was commanded, until their plant turned out to be a cluster (below).

A scheduled charge is capped too: at bar12 the forced-charging schedule's 4099 W charge was cut to
~510-690 W under a 1.00 kW cap ([the schedule run](../sources/bar12-import-limit-schedule-2026-11-07-summary.md)).
And P022 obeys, over the cable and through a WiNet-S, EMS and schedule
([gerd](../sources/gerd-import-limit-2026-11-08-summary.md),
[the schedule](../sources/gerd-import-limit-schedule-2026-11-08-summary.md)). So on P020, P022 and P023, cable and
dongle, EMS and schedule, the cap has held every charge this repository commanded.

**Except at a cluster master, so far.** At [fwitten](../entities/installation-fwitten.md)'s master
SH10RT-V112 on P023, the charge commanded through 13050 and 13051 by the capability test, a 1090 W
cap left import at 1718 W against 1724 W before; the charge obeyed and the battery sat well above
its floor ([the run](../sources/fwitten-import-limit-engine-2026-11-22-summary.md)). Four
more caps there, on the master, the slave and both, under charges of 1250 W and 3601 W, did nothing
either, every word read back ([the cluster run](../sources/fwitten-import-limit-cluster-2026-11-24-summary.md)). The other failure on record,
swo14's on 01011.95.03, is a cluster master too. Backup mode, on at both, does not stop
it at a lone SH10RT on P020 ([the run](../sources/mkaiser-import-limit-backup-mode-2026-11-24-summary.md)), nor at [firetribe](../entities/installation-firetribe.md)'s lone SH6.0RT-V112 on P023 ([the diagnosis](../sources/sh60rt-v112-b001v000p023-3p-firetribe-anon-56336064800-battery-sbr096-meter-direct-lan-2-summary.md)). **ulfben's plant is a master/slave
pair as well**, by their own posts ([the source](../sources/github-ulfben-cluster-2026-11-24-summary.md)), so every failure on record is a cluster
and every lone inverter has obeyed.

**Measured at ulfben's now** ([the run](../sources/sh10rt-v112-b001v000p023-3p-ulfben-anon-35703533520-battery-sbr256-meter-direct-lan-summary.md)): the master on P023, over the cable, evcc and the YAML package
stopped, the charge the capability test's own through 13050 and 13051. A 1330 W cap left import at ~1960 W, the word
read back, the 1250 W charge obeying exactly. So the owner's report holds with every unknown above settled: P023, the
EMS registers, nothing else polling. Three cluster masters fail, every single inverter obeys.

What would answer the rest: **a cluster with backup mode off**. All three masters had it on (13075 0xAA), and backup
mode alone does not stop the cap at a single inverter (mkaiser, firetribe).
