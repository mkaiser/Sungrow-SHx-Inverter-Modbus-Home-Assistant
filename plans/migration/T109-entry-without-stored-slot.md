# T109 - Legacy slot: an entry with no stored slot (hard constraint)

`SungrowOptionsFlow._async_slot` (`config_flow.py`) measures an absent `CONF_LEGACY_SLOT` and writes the result when
the entry switches **Entity IDs**, where `migration.stored_legacy_slot` reads an absent key as the unsuffixed slot;
the result can refuse the way back to legacy ids, or take another slot.

Proposed: measure only for a diagnostics entry or a stored `None`, and read an absent key on a devices entry as
`""`. The wiki's legacy-slot page and the migration guide describe that, not the code. Open for the maintainer.

## Status

- 2026-11-28: moved here from `Todo.md`'s entry; nothing started.
