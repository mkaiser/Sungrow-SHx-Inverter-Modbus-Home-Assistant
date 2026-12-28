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

- **On [P023](firmware-sapphire-h-b001-v000-p023.md) it reads 0 W while the strings produce little.** At
  [fwitten](installation-fwitten.md)'s pair, through a morning's ramp
  ([first light, 2026-12-28](../sources/witten-low-light-5017-2026-12-28-summary.md)): 0 W on every poll below a
  tracker sum (MPPT voltage times current) of about 100 W; from there to about 200 W single polls carry the real
  figure and the next reads 0 W again; from 200 W up it never read 0 W. The running state was 0x0040 throughout.
  The committed readings fit: four from three SH10RTs at 0 W beside 104-160 W
  ([peter-sm, 131 W](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-4-summary.md),
  [peter-sm, 111 W](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-13-summary.md),
  [160 W](../sources/sh10rt-b001v000p023-3p-anonymous-anon-725337-battery-unknown-meter-direct-lan-summary.md),
  [104 W](../sources/sh10rt-v112-b001v000p023-3p-anonymous-anon-334551-battery-sbr128-meter-direct-lan-summary.md)),
  one at 105 W beside 82 W, a poll that caught the figure
  ([peter-sm, third-party battery](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-thirdparty-meter-direct-lan-summary.md)),
  and a match from 257 W up
  ([257 to 328 W](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-6-summary.md),
  [282 to 291 W](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-20-summary.md)).
- **Where it answers, it agrees with the tracker sum** within the current's step: 13 to 15 W apart on average over
  361 polls of that morning.
- **The 0 W is not the inverter's own consumption subtracted.** In the same recording, wherever 5017 answers it sits at
  the tracker sum (8 to 15 W above it from 100 to 150 W, 2 to 9 W above from 200 to 300 W), where a consumption taken
  off would leave it lower by the same amount throughout; and it jumps between 0 and the whole figure from one poll to
  the next, not down to 0 by degrees. While it read 0 the inverters were feeding out: 109 W of AC output (13034) at a
  tracker sum of 126 W on the master and 73 W at 118 W on the slave, both means, the battery at 0. With the consumption
  covered and power left over, a net figure would not be 0. What is left is a floor below which this firmware does not
  report, which fits P020 and P022 reporting the same power; Sungrow documents none.
- **13002 leaves out what 5017 does not report on P023**: at both of fwitten's inverters the counter stepped to
  0.1 kWh when 5017's integral reached 0.100 to 0.104 kWh and to 0.2 kWh at 0.199 to 0.209 kWh, the integral with
  the tracker sum in place of each 0 W 0.025 to 0.03 kWh ahead both times. About 0.03 kWh a ramp.
- **P020 and P022 report low power**: 139 W at an MPPT sum of 173 W at mkaiser's
  ([P020](../sources/sh10rt-b001v000p020-3p-mkaiser-anon-373233-battery-thirdparty-meter-direct-lan-3-summary.md)),
  147 W at 201 W at gerd's ([P022](../sources/sh80rt-v112-b001v000p022-3p-gerd-anon-002678-battery-sbr096-meter-direct-lan-4-summary.md)).
- **The MPPT sum is coarse**: the currents come in 0.1 A steps, about 57 W per tracker at 570 V, so it can stand in for
  a 0 but not for the register.
- **The integration shows the tracker sum for that 0 W**: `Derived.pv_power` in
  `src/sungrow_modbus/hybrid_inverter/derived.py` gives 5017, or the tracker sum where 5017 reads 0, a tracker carries
  current and the inverter runs. `SungrowInverter.shown` hands it to the *Total PV input power* sensor, the Site, the
  flow card, inverter self consumption and the capability test's guards; the plausibility checks and the diagnosis
  read the register (`field`). Decided by what is read, not by firmware, so P020 and P022 never take it. *Daily PV
  generation* stays the inverter's counter.
