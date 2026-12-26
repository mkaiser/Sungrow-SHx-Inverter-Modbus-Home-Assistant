---
type: source
title: bleughb-sg-limit-recording-2026-12-26.md
source_path: raw/bleughb-sg-limit-recording-2026-12-26.md
ingested: '2026-12-26'
created: '2026-12-26'
tags: [string-inverter, sg5-0rs, bleughb, capability-test, power-limitation]
---

# bleughb's SG5.0RS pair under the owner's export limiting, 2026-12-26

The rows extracted from the recordings of two diagnostics downloads (issue #786), whose diagnosis
sections are the [North](sg5-0rs-1p-bleughb-anon-91627862515-2-summary.md) and
[South](sg5-0rs-1p-bleughb-anon-85541281016-2-summary.md) readings. Source: `.wiki/raw/bleughb-sg-limit-recording-2026-12-26.md`.

- **The output follows the setting (register 5008).** Over eight days South held 100 %; from 01:42 UTC the owner's automation set
  92, 65, 60, 17 and 23 %, and each 15-minute dump read the output within 4 % of that share of 5000 W (882 W at 17 %, 3047 W at
  60 %). One reading does not: 2999 W at 38 % in the South diagnosis at 03:55, taken while the setting moved.
- **Work state 0x8200, *dispatch run*, while limited**, and 0 (run) at 100 %, in every dump.
- **On North the capability test's limit was not the only one.** Its snapshot read 23.0 % at 03:47 and the diagnosis 26.0 % at
  03:51: the automation writes 5008 too. The first run judged *nothing measurable happened* from 1119 W before and 1353 W after an
  11.2 % limit, the second *could not tell*. With the setting moved by another writer neither says anything about the limit;
  the test now reads the written controls after the watch and calls such a run inconclusive
  (`src/sungrow_modbus/capability_test/documented.py`, `_moved_meanwhile`).
