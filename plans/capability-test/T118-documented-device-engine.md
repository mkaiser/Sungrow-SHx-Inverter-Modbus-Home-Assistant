# T118 - One capability-test engine for devices a protocol document describes

The SG, the iHomeManager and the Logger each document a handful of controls (T119-T121). The wallbox's engine
(`wallbox/capability_test.py`, 1307 lines) reuses almost nothing of the hybrid's; three more of its kind would be
three restores to get right. One declarative engine instead; the hybrid and the wallbox stay as they are.

## Design

`src/sungrow_modbus/capability_test/documented.py`:

- **`Control`**: register, width (U16/U32), `encodings` (the on and off words -- the iHomeManager's 8028 reads
  0x55/0xAA where its document says 0/1; **a write uses the encoding the device read**), range, a test value
  derived from the snapshot (inside the range, different from it), `write_order` / `restore_order`, and
  `readback`: `word`, `unproven` (a Logger's command register) or `none`.
- **`Check`**: the controls it writes, a `when` gate on live readings (daylight, exporting, running above a
  floor, SoC inside bounds), an `effect` observer over readings in time -> CONFIRMED / NO_EFFECT /
  INCONCLUSIVE (a cloud or an unmet gate is INCONCLUSIVE, never NO_EFFECT), its consent key.
- **Core**: `capability_test.procedure`'s `Clock`, `CODES`, `SEVERITY`; the shield of `engine.py:48-65`.
  **The snapshot is flushed before the first write, and the restore is
  [the restore](../../.wiki/wiki/concepts/capability-test-restore.md)'s**, run in `finally` and shielded, in
  `restore_order`, verified by word (by effect where readback is unproven); anything not put back is code 5.
- **Start/stop** (SG 5006, iHomeManager 8047, Logger 8002): `stopped_at` in the snapshot before the stop word;
  `ensure_running` re-sends the start and is code 5 if not running after 600 s (the hybrid restart's deadlines,
  `restore.py::_restart`, `procedure.py:149-176`).
- **Port**: read, read_fresh, write, as `WallboxPort`; on unit 247 the entry's one connection.
- **Ledger** `capability_test/documented_ledger.py` after `wallbox/ledger.py`. Firmware key: SG
  `(type code, ARM, DSP)`, iHomeManager its application version, Logger type code and version.
- **Integration** `custom_components/sungrow_modbus/documented_capability_test.py` after
  `wallbox_capability_test.py`: snapshot and ledger stores; a leftover logged at setup and put back first in the
  next run, never written at setup; a consent per check in the options, **off by default for anything that stops
  a device or moves a battery**; the mode select offers the extended modes once a table exists (lifting
  `diagnosis.py:487-497`, `diagnosis_entities.py:224-233`, `device_diagnosis.py`'s `async_start` and
  `_NeverRepeats`); auto repeat on `continuous.py`'s gate.

**The restore's shape** ([the restore](../../.wiki/wiki/concepts/capability-test-restore.md)): the shield loops
until the restore is done, a dropped stop write still sends the start and ends in code 5 if the device is not
seen running, and a snapshot flush that fails does not skip the fields after it; a restart finishes it within
Home Assistant's 100 s. The maintainer reviews this engine's restore.

## Tests

A fake port raising the real exception types: the restore on every exit (exception, cancellation, timeout,
refused write, link lost mid-restore); code 5 when the start never comes; snapshot before the first write;
restore order; the device's own encoding written back; unproven readback judged by effect; night and cloud
INCONCLUSIVE. A simulator run proves the code, not a finding.

## Status

- 2026-11-28: **the engine is built**, `src/sungrow_modbus/capability_test/documented.py`, with
  `tests/test_documented_capability_test.py` (21 cases against a fake device and clock, the real exception
  types). As designed above, and: a check the owner did not consent to is recorded without making the run
  code 3; a refused stop removes the control from the restore, since nothing changed; a restore that failed in
  its check is tried again at the end and reported once; `Outcome.not_restored` is code 5 only, and
  `Outcome.unverified` lists what was written back where nothing reads it (code 3). The cancellation test
  cancels on every pause from the stop until the device runs again, and fails against a shield that gives way
  after three. **Moved to T119**: the ledger and the integration (stores, leftover, consents, the mode
  select), which have nothing to run until a first table exists. Left here: the maintainer's review of the
  restore.
- 2026-11-30: the iHomeManager is its second table (T120), and an SG and an iHomeManager repeat their runs
  (`continuous._documented_tick`). The hybrid's and the standalone wallbox's restores now have this engine's
  shape too (the shield, the lost stop answer, the failed save). Left: the maintainer's review of the restore.
