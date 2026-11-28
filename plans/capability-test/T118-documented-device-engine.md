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
  **The snapshot is flushed before the first write; the restore runs in `finally`, shielded, never budgeted,
  deadlined or skipped**, in `restore_order`, verified by word (by effect where readback is unproven), and
  anything not put back is code 5 ([the restore](../../.wiki/wiki/concepts/capability-test-restore.md)).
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

## Tests

A fake port raising the real exception types: the restore on every exit (exception, cancellation, timeout,
refused write, link lost mid-restore); code 5 when the start never comes; snapshot before the first write;
restore order; the device's own encoding written back; unproven readback judged by effect; night and cloud
INCONCLUSIVE. A simulator run proves the code, not a finding.

## Status

- 2026-11-28: planned; waits for T117.
