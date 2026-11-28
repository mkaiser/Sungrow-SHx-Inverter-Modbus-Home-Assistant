# T105 - Addresses kept out of what is published

1. A guard test that every IPv4 literal in a tracked file is a listed stand-in. The allow-list wants the
   maintainer's review before it gates, as the wiki and `doc/` carry addresses too.
2. The diagnosis summary, which says it is safe to paste, prints the real host in its run-later and unreadable
   lines (`sungrow_diagnosis.py`).

## Status

- 2026-11-28: both done. `tests/test_no_real_addresses.py` gates in `make check`: every RFC 1918, link-local or
  CGNAT address in a tracked file is a network (last octet 0) or on `ALLOWED` with a reason, and an entry nothing uses
  fails too. The maintainer's three (178.35, .36, .125) are listed as theirs; 192.168.178.3, .9 and .20 stay as an
  example, a sort key and a route prefix. Four test addresses that looked copied from readings (178.123 and .141, "one
  dongle read wired and over WiFi"; .205; .214, a diagnosis `HOST`) moved to `192.0.2.0/24`. No known other owner's
  address was in the tree. The summary prints `<host>` in its run-later line and the last two octets for an unreadable
  port; the maintainer accepts two octets as publishable (2026-11-28). Left: the maintainer's read of `ALLOWED`; then this plan goes.
- 2026-11-28: moved here from `Todo.md`'s entry; nothing started.
