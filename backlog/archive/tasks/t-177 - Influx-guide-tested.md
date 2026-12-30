---
id: T-177
title: Influx guide tested
status: Done
assignee:
  - '@claude-beta-session'
created_date: '2026-12-12T06:59:15Z'
updated_date: '2026-12-30T07:54:11Z'
field_updated_at:
  status: '2026-12-30T07:54:11.082Z'
  assignee: '2026-12-29T21:56:37.177Z'
  content: '2026-12-30T07:54:11.082Z'
labels:
  - migration
  - agent-live
  - legacy-ids
milestone: m-4
dependencies: []
priority: medium
ordinal: 61000
workflow_history:
  - at: '2026-12-29T21:56:37Z'
    from: Dependency
    status: WIP
  - at: '2026-12-30T07:54:11Z'
    from: WIP
    status: Done
requires:
  - "hands: access to the maintainer's InfluxDB and a copy to write to"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Run doc/influx_migration_llm_guide.md and scripts/helpers/influx_copy.py against the maintainer's InfluxDB, which holds the YAML package's history, and fix what they get wrong.

influx_copy.py ran on gerd's InfluxDB 1.x (2026-12-26, wiki source gerd-influx-copy-2026-12-26). Left: the maintainer's database. The recipes of scripts/helpers/influx_migration.py go with T-307 (InfluxDB helper recipes), so this comes after it.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Decided with T-058 (Renames outside HA), 2026-12-12: the guide has never run against a real InfluxDB.

- *Needs*: read access to the maintainer's InfluxDB (version, bucket or database, retention and downsampling), and a copy to
  write to, never the production database.
- Nothing read from it goes into a commit, fixture or release (AGENTS.md): compare in `.testdata/` or the scratchpad, and test
  what it shows with synthetic values.
- Run the export of old and new ids from T-058 (Renames outside HA) against it, then the script's printed commands on the copy; check series count,
  first and last point and a sum per moved series against the original.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-29 23:16 CET (save): local InfluxDB 1.13.2 at 127.0.0.1:18086 (binary /tmp/influx-dl, data /tmp/influx-local, cold durations shortened to 30s/1m) holds a sample; scripts in /tmp/t177 (prod.py read-only guard, sample.py, verify.py, check_prod.py), raw results in .testdata/t177. Done: dry run, one pair, all pairs interrupted and resumed, all ok and equal to the reference; influx_migration.py's table and regex checked; step 6 tested locally (wiki concepts/influxdb-old-series). Production completeness check: 3 pairs done, the rest waits for the maintainer's go (python3 /tmp/t177/check_prod.py all, resumes). Owed fixes: guide step 6 bound (plan cut-off; lost plan) + domain/no FROM + compaction note; skill step 6 regex must go (double counts); influx_copy --only matching no pair should fail; Ctrl-C should say how to resume; tests. Uncommitted: wiki page, index, log.

2026-12-29 23:35 CET (save): fixes made, uncommitted: influx_copy.py (--only naming no pair refused, domain prefix forgiven; Ctrl-C says the same command resumes, exit 130; new --delete-statements printing the 1.x DELETE per verified pair from the plan file, no FROM, with domain, bounded at the cut-off), tests/test_influx_copy.py (+6), doc/influx_migration_llm_guide.md step 5 and 6, skills/sungrow-influx-migration/SKILL.md step 6, wiki concepts/influxdb-old-series + index + log. make check green (15766 passed). Running: production read-only check of all pairs (python3 /tmp/t177/check_prod.py all, log /tmp/t177/check_all.log, resumes from .testdata/t177/prodcheck.json), heap logged in /tmp/t177/heap.log. Next: disk estimate (points x bytes per point measured locally), status log, report; commit only after the maintainer's OK.

2026-12-29 23:46 CET: all done but the maintainer's decisions. Production read-only check of every pair finished: the earlier copy is complete (figures in chat and .testdata/t177 only). Disk estimate given in chat (old points x the bytes freed per deleted point measured locally, about 20). Fixed, uncommitted: scripts/helpers/influx_copy.py (--only naming no pair refused, domain prefix forgiven; Ctrl-C prints how to resume, exit 130; --delete-statements prints the 1.x DELETE per verified pair from the plan file: no FROM, the domain, the plan's cut-off), tests/test_influx_copy.py (+6 tests), doc/influx_migration_llm_guide.md steps 5 and 6, skills/sungrow-influx-migration/SKILL.md step 6, wiki concepts/influxdb-old-series with index and log. make check green. Untested: the 2.x paths (T-307 (InfluxDB helper recipes)), the delete's space coming back at the default 4 h (seen at a 1 min setting only), a delete on production (maintainer's decision). Local test InfluxDB still running on 127.0.0.1:18086 (/tmp/influx-local); stop with pkill -INT -f '[i]nfluxd -config /tmp/influx-local'. Next: commit after the maintainer's OK, then archive or Verify.

2026-12-30 09:00 CET: committed 9492467. Done; the 2.x paths stay with T-307 (InfluxDB helper recipes). Whether to delete the old series on the maintainer's InfluxDB is the maintainer's own call, not a task.
<!-- SECTION:NOTES:END -->
