# T119 - The SG's capability test, from SG protocol V1.1.58

On T118's engine. Holding registers by document number (`reg()` subtracts 1), Sungrow's *Modbus Register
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

## Integration, moved here from T118

The SG is the first table, so it brings the pieces T118 left: `capability_test/documented_ledger.py` (after
`wallbox/ledger.py`, keyed by the `(type code, ARM, DSP)` firmware triple), and
`custom_components/sungrow_modbus/documented_capability_test.py` (after `wallbox_capability_test.py`: the
snapshot and ledger stores, a leftover logged at setup and put back first in the next run, a consent per
check in the options, off by default for start/stop, and the extended modes on the SG's mode select).

## Status

- 2026-11-28: planned; waits for T118. T031 and T033 hang on it and on an SG recording (T117).
