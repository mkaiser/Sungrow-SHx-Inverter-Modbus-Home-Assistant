# T091 - *Daily consumed energy*'s `last_reset`, confirmed by #797's reporter

Built (`hybrid_inverter/daily_cycle.py`), released in 0.1.0a57, and it passed a midnight and a restart at two
houses (`.wiki/wiki/sources/daily-reset-midnight-2026-11-26-summary.md`). Left: ask at #797, once the maintainer
gives the go.

Known limit: with one counter alone above 0.5 kWh, its misread as zero looks like a reset and counts that day
twice.

## Status

- 2026-11-28: moved here from `Todo.md`'s entry; nothing started.
