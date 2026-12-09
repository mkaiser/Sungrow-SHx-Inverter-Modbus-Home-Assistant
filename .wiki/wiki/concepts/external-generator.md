---
type: concept
title: A generator the inverter cannot see
tags: [load-power, external, options]
created: '2026-10-29'
---

# A generator the inverter cannot see

A non-Sungrow inverter behind the same grid meter makes `load_power` low by
exactly its output. The [SH-RT](../entities/device-sh-rt.md) computes load
from its own output plus grid import, so it never sees the other generator.

`custom_components/sungrow_modbus/external.py` adds that output back from
entities another integration owns. It is the one place a value comes from
Home Assistant rather than Modbus, which is why it is not in `src/`. It is
also the one place where an entity's existence is an **option** rather than
a probed fact.

## A cluster slave is one too

A master/slave cluster's slave is a generator its master's figures leave out
in the same way, measured at [swo14](../entities/installation-swo14.md): the
host's load read -1650 W while the slave made 2450 W
([the reading](../sources/sh10rt-20-3p-swo14-anon-00541024454-battery-thirdparty-meter-direct-lan-3-summary.md)).
The slave has no meter, so its own load says nothing of the house either.

`custom_components/sungrow_modbus/site.py` adds the cluster up once the owner
has named its master and slaves: the master's load plus the slaves' AC output.
Energy needs one balance over every inverter's counters, because each
inverter's own consumption is clamped at zero (`Derived._consumed`) and a
master exporting its slaves' production runs below it. A slave also named in
the external option is counted once.

Adding a slave's AC output to the master's load is arithmetic from that one
measured moment; no cluster's *Site* load has been held against an independent
meter yet.
