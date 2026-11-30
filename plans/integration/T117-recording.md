# T117 - A recording on every entry, read only, until stopped

A diagnosis reads a device once. An SG read at night shows no tracker current, an iHomeManager read at noon no
night, and a Logger has never been read at all. A recording keeps reading until the owner stops it, and the
diagnosis document carries it, so an owner without a VPN to us can still give a day or a week of evidence.
It writes nothing.

## Design

- **A switch, *Diagnosis: recording*, on every entry** (hybrid, SG, wallbox, iHomeManager, Logger), beside the
  mode select, not a mode: it runs beside auto repeat or a single extended run. It writes nothing, so no
  `capability_test` permission, and it **resumes after a restart** (unlike auto repeat, there is no leave to
  lose). Named in `diagnosis_entities.DIAGNOSIS_ENTITIES` and `naming.OVERRIDES`; `make gen`.
- **Readings every minute**, the fields the entry's coordinators decoded at their last poll: no extra Modbus
  traffic. Delta-encoded (only what changed since the row before), a full row every hour.
- **A raw dump** of the kind's bands (`dump.SG_BANDS`, `DUMP_BANDS`, `WALLBOX_BANDS`, `IHOMEMANAGER_BANDS`,
  `LOGGER_BANDS`) every 15 min, every 60 min on a hybrid (large bands, few sessions:
  [contention](../../.wiki/wiki/concepts/contention.md)), kept as the words that changed. Polling paused as
  `diagnosis_document.async_build` pauses it. **Unit 247 takes one connection a port**: the iHomeManager's and the
  Logger's dump use the entry's own client and never open a second.
- **The Logger has no coordinator.** A read-only one, one tier, over `logger/registers.py`, feeds the recording;
  it makes no entities (those wait for T041).
- **Library** `src/sungrow_modbus/recording.py`: `Recording` -- `sample`, `dump`, the encoding both ways,
  `document()` (`{schema, started, last, samples, dumps, ...}`). No Home Assistant imports.
- **Integration** `custom_components/sungrow_modbus/recording.py`: `RecordingRunner` -- the two timers (as
  `DiagnosisRunner._async_start_observing`), a JSON line per sample appended to
  `.storage/sungrow_modbus/recording.<entry_id>.jsonl` in the executor (a crash loses one line), a 50 MB cap at
  which it stops and says so, the file removed with the entry and when the owner clears it.
- **Delivery**: every diagnosis document and *Download diagnostics* carries `recording`; switching off offers it
  through the diagnosis notification and `download.py`, gzipped when large; one summary line.
- **Privacy**: the serial masked for every kind, the iHomeManager's 8645-8650 (a managed device's serial as text)
  included; no address (T105).
- **SG read-only map additions**, `SgControls` on the slowest tier: holding 5006 (start/stop), 5010/5011/5015
  (export limitation), 5016 (installed PV), 5036 (reactive mode), 5039 (limitation in kW); input 5081-5082.
- **Wiki**: raw notes of the three documents' control tables (SG V1.1.58, iHM V1.0.2, Logger 1.0.2.9; names and
  statements only), and the four device pages; see T119-T121 for what each says.

## Status

- 2026-11-28: built, not yet released. `src/sungrow_modbus/recording.py` (records, deltas, `expand`, `words`,
  `mask_serial_words`), `custom_components/sungrow_modbus/recording.py` (`RecordingRunner`, `Source` per kind),
  the switch *Diagnosis: record* (an "-ing" name is reserved for binary sensors) and the button *Diagnosis:
  recording, clear* on every entry, `recording` in every diagnosis document and *Download diagnostics*, a
  document over 5 MB served gzipped (`download.py`). Tests: `tests/test_recording.py`,
  `tests/test_recording_entry.py`. Two changes from the design above: **the Logger gets no coordinator** --
  its readings are decoded from its own dump, every 5 min, which reads the same registers; and of the SG map
  additions only **5006 (start/stop)** went in, into `SgPowerLimit`'s block, because every SG diagnosis
  answers 5006-5008 while 5010-5040 hold refusals (5020) that would fail a block -- the dump records them all.
  Left: a preview release; then the asks in `device-diagnosis/devices-wanted.md` (rows 2, 4, 9: an
  iHomeManager, a Logger and an SG recording across a sunny day) and a #786 reply for nicklas-la, after the
  maintainer's go; then this plan goes.
- 2026-11-30: the maintainer's go for the asks. devices-wanted rows 2 (iHomeManager) and 9 (SG) ask for a
  recording and the extended test on auto repeat; row 4 (Logger) for a recording. Left: the #786 announcement,
  which the maintainer posts (a draft, never posted by an agent).
