# T110 - Kept capability test runs whose transport is unknown

`ledger.fold_key` keys a run with `direct_connection` None as a dongle run, so on a cable house one such run wipes
up to 30 days of kept cable runs.

Proposed: `async_ledger_add` treats an unsettled run like a dry run, kept only for its own document, at the price
of auto repeat asking again. Open for the maintainer.

## Status

- 2026-11-28: moved here from `Todo.md`'s entry; nothing started.
