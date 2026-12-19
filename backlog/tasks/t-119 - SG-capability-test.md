---
id: T-119
title: SG capability test
status: Hands
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-18T13:26:06Z'
labels:
  - inverter
  - agent
milestone: m-4
dependencies: []
priority: medium
ordinal: 10000
requires:
  - "hands: an SG owner's daylight run with start/stop allowed, or the extended test on another SG firmware (devices-wanted row 9)"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Test the SG's start/stop and, on a second firmware, its power limitation, from SG protocol V1.1.58.

The power limitation obeyed on an SG15RT (2026-12-04); start/stop has never been run.

*Unblocked by*: an SG owner's run in daylight with start/stop allowed, or any other SG model's extended test.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
**The SG's capability test, from SG protocol V1.1.58**

On T-118's engine. Holding registers by document number (`reg()` subtracts 1), Sungrow's *Modbus Register
Protokoll SG 5.0 - 110* V1.1.58 §3.2 a), against the four SG dumps in `device-diagnosis/results/string_inverter/`:

- **5006 Start/Stop, 0xCF start, 0xCE stop** -- 0xCF on all four, the SG15RT's too while 5038 read Standby.
- 5007 power limitation switch (0xAA/0x55), 5008 setting 0.1 % -- 0xAA/1000; **the SG15RT 0xAA/1100**, and 5039
  (the limitation in 0.1 kW) 165 = 110 % of 15 kW: that looks like the overload ceiling (5020, "RT Series"), not
  evcc's "resets to 110 % while off". The test settles which.
- 5010/5011/5015 export limitation switch, W, % -- **the SG10RT has one set** (0xAA, 866 W, 69.9 %).
- Work state, input 5038: Run 0x0, Stop 0x8000, Key stop 0x1300, Standby 0x1400, Initial standby 0x1200,
  Starting 0x1600, Derating 0x8100, Alarm 0x9100, Dispatch 0x8200, Fault 0x5500.

## Checks (daylight; work state Run or Derating; AC power over a floor)

1. **Power limitation readback**: 5007 then 5008; restore the setting, then the switch. Record what 5008 reads
   once the switch is 0x55.
2. **Power limitation effect**: a limit near half the present output (5008 against 5039); total active power
   (5031) follows, and recovers after the restore.
3. **Start/stop**, consent off by default, only from Run: 0xCE -> Stop and 0 W -> 0xCF -> Starting -> Run and
   power above 0.

Never written: export limitation (a site's grid setting), clock 5000-5005, power factor and reactive power 5019,
5036, 5037, overload 5020.

## Integration, moved here from T-118

The SG is the first table, so it brings the pieces T-118 left: `capability_test/documented_ledger.py` (after
`wallbox/ledger.py`, keyed by the `(type code, ARM, DSP)` firmware triple), and
`custom_components/sungrow_modbus/documented_capability_test.py` (after `wallbox_capability_test.py`: the
snapshot and ledger stores, a leftover logged at setup and put back first in the next run, a consent per
check in the options, off by default for start/stop, and the extended modes on the SG's mode select).
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
- 2026-11-30: **auto repeat for an SG**, at the maintainer's request, to collect the measurements faster. The mode
  select offers *Extended test (auto repeat)* on an SG and starts there, as on a hybrid; `continuous._documented_tick`
  runs the hybrid's gaps and quiet on the SG's own ledger: `documented_ledger.awaited` / `due` against
  `sg.NEEDS` (the readback needs the inverter feeding the grid, the effect and start/stop output over 20 % of
  the rating, judged on the last poll, `documented_capability_test.polled_sample`), each check tried at most
  `documented_ledger.MAX_ATTEMPTS` (3) runs that tried it (`Step.tried`: an unmet gate is INCONCLUSIVE but was
  not tried; a device state with no safe value was). Auto repeat leaves out what kept runs established (`Options.skip`, recorded as such); a single run
  still does every consented check. A run that leaves settings changed switches it off, as on a hybrid. The
  iHomeManager and the Logger have no test to repeat yet (T-120 (iHomeManager capability test), T-121 (Logger capability test)).

- 2026-11-28: **built, not released.** The table is `src/sungrow_modbus/string_inverter/capability_test.py`, the
  ledger `src/sungrow_modbus/capability_test/documented_ledger.py`, the integration
  `custom_components/sungrow_modbus/documented_capability_test.py`: part B of an SG's diagnosis in the new
  *Extended test (single run)* mode, the snapshot and the runs kept in Home Assistant's store, a leftover reported
  in Repairs at setup and put back by the repair or the next run, and two consents in the options (the
  limitation on until switched off, start/stop off until switched on). Every SG document carries the kept runs
  as `sg_capability_test`. Engine change: the restore decides code 5 once, at its end, from what it leaves; and
  `MappedDevice.async_write_words` writes raw words for it. Tests: `tests/test_sg_capability_test.py` (a fake SG,
  the ledger, an SG entry end to end, the leftover and its repair). **No auto repeat** for an SG yet: what it
  should wait for wants a run on hardware first. Left: a preview release, then an SG owner's run in daylight
  (bleughb, nicklas-la), ingested; then T-031 (SG per-string words) and T-033 (SG MPPT counts) can close.

2026-12-03 18:50 CET: nicklas-la ran the extended test on auto repeat across a sunny day (#786); it never ran: peak 1058 W, 7 % of 15 kW, under EFFECT_FLOOR's 20 %. Open for the maintainer: a check that sets the limit below current output instead, so a winter day can judge it.

2026-12-03 20:03 CET: the maintainer chose to limit below the output: the effect check now writes half the output from 400 W and 4 % of the rating, and keeps CONFIRMED only if the output rises again after the restore (documented engine's `released`). Committed, not released. Still waits on an SG owner's daylight run.

2026-12-10: nicklas-la ran auto repeat on 0.1.67 and 0.1.68 (#786); the results are not in the downloads, because an SG's download leaves the kept runs out (T-165 (SG download runs)). No effect check was completed on 2026-12-08 although output was 600 W or more from 11:13 to 12:48 UTC. To look at once the runs arrive: whether the WiNet-S reads 5008 back stale after a write (OFF_BY, three tries, then auto repeat gives up), which would end both checks within seconds.

2026-12-18 CET: power limitation effect established on nicklas-la's SG15RT (2026-12-04, 627 -> 295 W); start/stop never run anywhere (no leave). Source: .wiki/wiki/sources/sg15rt-3p-nicklas-la-anon-40465845536-6-summary.md.
<!-- SECTION:NOTES:END -->
