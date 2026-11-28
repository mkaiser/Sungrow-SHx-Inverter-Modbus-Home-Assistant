# T107 - Tooling fixes

- `screenshot.py` defaults to :8125, `make dev-real`'s port, and its `diagnosis-running` shot starts an extended
  run that writes: give it a port of its own, and refuse unless the host is the simulator. It also waits for a
  setup step that no longer exists.
- `sync_version.py --set` writes `pyproject.toml` before it knows the rest can be written, and ignores `--expect`
  without `--check`.
- `generate_devices_wanted.py` points at the wanted list's "item 7" by number.
- `generate_simulator_registers.py`'s keys are literal addresses rather than `reg()`.
- `ihomemanager_direct._destination` overwrites the last candidate where `probe._destination` falls back to a
  timestamped name.
- The managed wallbox test script cannot target a slave inverter (`--unit`) or try a wallbox at unit 2 or 4.

## Status

- 2026-11-28: moved here from `Todo.md`'s entry; nothing started.
