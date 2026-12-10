---
type: entity
title: Register 13100 (backup reserve)
tags: [register, holding, write, battery, backup, forced-discharge, capability-test]
created: '2026-12-10'
---

# Register 13100 (backup reserve)

Holding register 13100, the state of charge kept back for an outage, 1 % per count: the integration's
`battery_reserved_soc_for_backup` (`src/sungrow_modbus/hybrid_inverter/registers.py`). Backup mode itself is 13075,
`0xAA` on and `0x55` off.

## With backup mode on, a forced discharge stops at the reserve

Every forced discharge of 1250 W the diagnoses hold near the reserve:

| House | Backup mode | SoC | Reserve | Battery during |
| --- | --- | --- | --- | --- |
| [Mike Grant, SH15T, P067](../sources/sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-4-summary.md) | on | 60.0 % | 60 % | **0 W** |
| [the same, five days later](../sources/sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-5-summary.md) | on | 30.0 % | 30 % | **0 W** |
| [the same, earlier](../sources/sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan-summary.md) | on | 44.2 % | 5 % | 1250 W |
| [firetribe, SH6.0RT-V112, P023](../sources/sh60rt-v112-b001v000p023-3p-firetribe-anon-56336064800-battery-sbr096-meter-direct-lan-3-summary.md) | on | 8.8 %, 10.0 %, 10.5 % | 10 % | **0 W**, three times |
| the same | on | 11.6 %, 11.7 % | 10 % | 1251 W, twice |
| [mkaiser, SH10RT, P020](../sources/sh10rt-b001v000p020-3p-mkaiser-anon-37323352958-battery-thirdparty-meter-direct-lan-6-summary.md) | off | 31.2 % | 51 % | 1017 W |

So the reserve is a floor for a forced discharge, above `battery_min_soc` (5 % at Mike Grant's, 0 % at firetribe's), and only
while backup mode is on. At firetribe's it let go about 1 % above the reserve. firetribe's three alone could be
the pack's own floor near empty ([the capability test](../concepts/capability-test.md)); Mike Grant's at 60 % and 30 % cannot.
Nobody has moved the reserve under a running forced discharge, which would prove it.

## For the capability test

Its forced discharge and its manufactured export are tried only 5 % above the higher of `battery_min_soc` and, with backup
mode on, the reserve (`discharge_floor`, `src/sungrow_modbus/capability_test/procedure.py`). Up to 0.1.68 they were not gated
on the reserve, so "nothing measurable happened" in a run of such a version, with the battery at its reserve, says nothing
about the firmware.
