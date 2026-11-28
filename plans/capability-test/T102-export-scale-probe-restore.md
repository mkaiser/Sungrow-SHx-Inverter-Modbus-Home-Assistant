# T102 - Restore safety: 13074's probe (hard constraint)

In `hybrid_inverter/export_scale.py` the write that lifts feed-in limitation sits outside the `try` that restores
13087, and `_put_back` stops at its first failed read. `readback._measure_export_scale` catches only
`ModbusError`, so a timeout ends the run as code 1.

Needs the maintainer's review, as T101.

## Status

- 2026-11-28: moved here from `Todo.md`'s entry; nothing started.
