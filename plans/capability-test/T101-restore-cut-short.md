# T101 - Restore safety: the capability test's restore can still be cut short (hard constraint)

Three findings of the code review (T100):

1. Both `_shielded` helpers (`capability_test/engine.py`, `wallbox/capability_test.py`) give way on a fourth
   cancellation, where `wallbox/managed_test._shielded` loops until done.
2. A stop write that comes back `DROPPED` sends no start and ends without exit 5 (`capability_test/restore.py`,
   beside T079).
3. A snapshot flush that raises inside the restore (`base._touch`) leaves the fields after it unrestored.

Each change needs the maintainer's review, since it touches the restore and exit 5's meaning.

## Status

- 2026-11-28: moved here from `Todo.md`'s entry; nothing started.
