# T095 - A wallbox's session energy falling in the test's own restart reads as a failure

At gerd's AC22E-01 on 0.1.0a57 "wallbox energy counters never fall" failed on 1600 to 218 Wh and 1279 to 274 Wh, two
falls on 2026-11-25, when the extended test ran twice. The stop/start check most likely restarts the count while
the session minutes run on; inferred from the timing, not watched.

To do: match the falls and the test's stop by time (gerd's Home Assistant history), then make the check ignore that
fall.

## Status

- 2026-11-28: moved here from `Todo.md`'s entry; nothing started.
