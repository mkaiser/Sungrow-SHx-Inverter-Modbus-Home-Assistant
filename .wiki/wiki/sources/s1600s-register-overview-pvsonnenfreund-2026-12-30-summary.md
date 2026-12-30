---
type: source
title: s1600s-register-overview-pvsonnenfreund-2026-12-30.md
source_path: raw/s1600s-register-overview-pvsonnenfreund-2026-12-30.md
ingested: '2026-12-30'
created: '2026-12-30'
tags: [s1600s, microinverter, registers, power-limitation, holding-registers]
---

# The S1600S register overview, by its owner

`raw/s1600s-register-overview-pvsonnenfreund-2026-12-30.md` is the overview the owner of two
[S1600S microinverters](../entities/device-s1600s.md) attached to discussion #773 on 2026-12-30, after their two
diagnoses ([one](s1600s-pvsonnenfreund-anon-067133-summary.md), [the other](s1600s-pvsonnenfreund-anon-335471-summary.md)).
It replaces [their October list](s1600s-registers-pvsonnenfreund-2026-10-24-summary.md) where the two differ, and
marks each register *Confirmed* (against the app, iSolarCloud, another measured value or a switching test in the app),
*Assumed* or *Unknown*. **Only Modbus reads; every switching test was done in the app or the web portal.**

| Fact | Value |
| --- | --- |
| Evidence | one owner, two units on `PEARL-S_03001.02.04` (not independent proof, by the owner) |
| Transport | Modbus TCP, port 502, unit 1 |
| Numbering | register numbers, one above the protocol address, as here |
| Leave | granted in #773: use the list and the overview, credit PVSonnenfreund |
| Not in it | a daily yield (none found), how many connections it takes, the grid protection settings (30266-32551, left out) |

## What it adds

- **The power limitation is holding 31204 (switch) and 31206 (value)**: 31204 0xAA on, 0x55 off, *Confirmed* by
  switching in both directions in the app; once it did not follow a change in the web portal, the unit in standby or
  starting. 31206 is the limit in 0.1 W (8000 for 800.0 W), *Assumed*. Gradients at 31201, 31202, 31209 and 31210
  (1 %/min, 39). Both lie outside the holding range the diagnosis reads.
- **Input 5506 and 5509 are the limitation's readback**: 5506 the state (0 off, 2 on, *Confirmed* by switching; 32
  probably ramp-up; 256 and 8192 unexplained), 5509 the limit in 1 W (*Confirmed*, only 800 seen). The diagnoses hold
  0 at 5506 and 800 at 5509 (their dumps are keyed by protocol address: 5505 and 5508).
- **The codes of 5221**: 0x0000 running, 0x8200 running with the limitation on, 0x1300 stopped, 0x1400 standby,
  0x1600 starting, by iSolarCloud and switching tests.
- **Holding registers below 32200**: 9 the operating state (768 running), 18, 20, 21, 23-25 mirrors of input values,
  30020-30025 the clock, 30268 a voltage for power reduction, 31225 the installed PV power (0.01 kWp, 1.26 and 1.76),
  32529 and 32530 counters. None of these is in the diagnoses.
- **32214 is not 5232**: it read 25 to 36 while 5232 read 0 and the unit drew from the grid; apparent power or the
  magnitude of active power, not settled. 32223 is always 2, meaning unknown (not insulation).
- **4990 and 5000 do not answer**, as input or holding; 2505 is the serial, the same as 5378.
- **Device type code 0x0904 at input 2515 and 5373**, *Assumed*: the same on both units, no other model to compare.
- **Rejections where the diagnosis recorded silence**: input 4950-5215 and holding 5000-5159 are `no_answer` in the
  diagnoses; the owner's own scans got an exception response there (code not recorded). See
  [a failed read is not a refusal](../concepts/failed-read-is-not-refusal.md).
- **A block read across input 30339 came back shifted by one address**, on both units; the owner suggests not reading
  across it. Compare [padded frames](../concepts/padded-frames.md).
- **Offline at night**; in the morning it may fall back to standby several times, and shortly after connecting it drew
  about 30 W from the grid with 5232 at 0 and the power factor negative.
