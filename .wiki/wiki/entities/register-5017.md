---
type: entity
title: Register 5017 (total DC power)
tags: [register, input, pv, firmware]
created: '2026-12-27'
---

# Register 5017 (total DC power)

Input registers 5017-5018, U32 little-endian, the inverter's PV input power in W: `total_dc_power` in
`src/sungrow_modbus/hybrid_inverter/registers.py`, the *Total PV input power* sensor, and the PV that the power flow
card, site PV power, [inverter self consumption](../concepts/inverter-self-consumption.md) and the capability test
read. 13002 (daily PV) follows its integral at [mkaiser](installation-mkaiser.md)'s P020
([the MPPT energy days](../sources/mppt-energy-days-2026-11-26-summary.md)).

- **On [P023](firmware-sapphire-h-b001-v000-p023.md) it can read 0 W while the strings produce.** Four committed
  readings from three SH10RTs: MPPT voltage times current 104-160 W, AC output positive, running state 0x0040, and 5017
  at 0 ([peter-sm, 131 W](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-4-summary.md),
  [peter-sm, 111 W](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-13-summary.md),
  [160 W](../sources/sh10rt-b001v000p023-3p-anonymous-anon-72533706553-battery-unknown-meter-direct-lan-summary.md),
  [104 W](../sources/sh10rt-v112-b001v000p023-3p-anonymous-anon-33455145473-battery-sbr128-meter-direct-lan-summary.md)).
  From 257 W up it matches the MPPT sum
  ([257 to 328 W](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-6-summary.md),
  [282 to 291 W](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-20-summary.md)).
- **But not by power alone**: one P023 reading gave 105 W at an MPPT sum of 82 W
  ([peter-sm, third-party battery](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-thirdparty-meter-direct-lan-summary.md)).
  What decides the zero is unknown; each reading is a single snapshot.
- **P020 and P022 report low power**: 139 W at an MPPT sum of 173 W at mkaiser's
  ([P020](../sources/sh10rt-b001v000p020-3p-mkaiser-anon-37323352958-battery-thirdparty-meter-direct-lan-3-summary.md)),
  147 W at 201 W at gerd's ([P022](../sources/sh80rt-v112-b001v000p022-3p-gerd-anon-00267885816-battery-sbr096-meter-direct-lan-4-summary.md)).
- **The MPPT sum is coarse**: the currents come in 0.1 A steps, about 57 W per tracker at 570 V, so it can stand in for
  a 0 but not for the register.

Wanted: a dusk recording on P023 with 5017, the MPPT voltages and currents, AC output, battery
power and 13002, to find what decides the zero and whether 13002 misses the same energy. The entry's read-only
*Diagnosis: recording* switch takes one: every polled reading once a minute, handed over by *Download diagnostics*
(`custom_components/sungrow_modbus/recording.py`). The capability test does not, since it counts a poll as daylight
only from 1000 W (`DAYLIGHT_W`). A fallback to the MPPT sum
waits on it: T-272 (PV power below 5017).
