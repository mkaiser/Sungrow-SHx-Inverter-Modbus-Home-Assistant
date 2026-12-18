---
type: entity
title: Installation nicklas-la
tags: [installation, nicklas-la]
created: '2026-11-28'
---

# Installation nicklas-la

A three-phase [SG15RT](device-sg-rt.md) string inverter with no battery, read through its
[WiNet-S](device-winet-s.md) from Home Assistant's diagnosis entry on 2026-11-27, at night with
the panels under snow.

- **The SG read block answers through the dongle** as on the SG10RT, and the power limitation
  (holding 5007 / 5008) reads switched on at 110.0 %.
- Every tracker and the meter block read 0 at night. **The owner reports four strings on two
  MPPTs** ([#786, 2026-11-28](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/786#issuecomment-7244214127)),
  which is the 2 `MPPT_COUNTS` gives the SG15RT (`src/sungrow_modbus/string_inverter/registers.py`).
- **A recorded sunny day measured it**: MPPT1 and MPPT2 produce and MPPT3 to MPPT12 read 0 all day;
  the peak was 1058 W, 7 % of the rating, so the extended test on auto repeat never ran
  ([the recording](../sources/nicklas-la-sg15rt-recording-2026-12-03-summary.md)). The test
  then waited for output past 20 %; it now judges from 600 W here (400 W and 4 % of 15 kW), which
  that day passed from about 09:15 to 12:50 UTC.
- **A second recorded day on 0.1.65** repeated it: two trackers, peak 1273 W (8.5 %), output 600 W or more
  from 09:11 to 13:13 UTC, enough for 0.1.65's check, yet no test result in the download
  ([the recording](../sources/nicklas-la-sg15rt-recording-2026-12-04-summary.md)).
- **A third recorded day, on 0.1.67**: peak 957 W, 600 W or more from 11:13 to 12:48 UTC, and no run longer than a
  minute in it. The owner had auto repeat on and saw a run finish a minute after sunrise, at about 100 W, that day
  and the next on 0.1.68. Its result is not in the downloads, because an SG's download left the kept runs out up
  to 0.1.68; kept for 30 days, they come with the first download from a later version
  ([the recording](../sources/nicklas-la-sg15rt-recording-2026-12-08-summary.md)).
- **The power limitation obeyed** on 2026-12-04 at 09:12 UTC, 627 W limited to 295 W under 2.1 % (315 W), the
  first watched on any SG. It arrived with the first download from 0.1.75, which carries the 13 kept runs; the run the
  owner started on 2026-12-16 found 12 W and had nothing else open ([the download](../sources/sg15rt-3p-nicklas-la-anon-40465845536-6-summary.md)).
- No meter answers: the meter block read 0 while the inverter fed in (same source).

## Diagnoses

- [SG15RT, anon-40465845536, at night](../sources/sg15rt-3p-nicklas-la-anon-40465845536-summary.md)
- [SG15RT, anon-40465845536, after sunset on 2026-12-03](../sources/sg15rt-3p-nicklas-la-anon-40465845536-2-summary.md),
  with [the day's recording](../sources/nicklas-la-sg15rt-recording-2026-12-03-summary.md)
- [SG15RT, anon-40465845536, after sunset on 2026-12-04](../sources/sg15rt-3p-nicklas-la-anon-40465845536-3-summary.md),
  with [the day's recording](../sources/nicklas-la-sg15rt-recording-2026-12-04-summary.md)
- [SG15RT, anon-40465845536, after sunset on 2026-12-08](../sources/sg15rt-3p-nicklas-la-anon-40465845536-4-summary.md) and
  [after sunrise on 2026-12-09](../sources/sg15rt-3p-nicklas-la-anon-40465845536-5-summary.md), with [their recording](../sources/nicklas-la-sg15rt-recording-2026-12-08-summary.md)
- [SG15RT, anon-40465845536, a download from 0.1.75 with the kept extended-test runs, 2026-12-16](../sources/sg15rt-3p-nicklas-la-anon-40465845536-6-summary.md)
