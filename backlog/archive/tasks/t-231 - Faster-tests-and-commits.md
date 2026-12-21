---
id: T-231
title: Faster tests and commits
status: Done
assignee:
  - '@claude'
created_date: '2026-12-21T09:39:57Z'
updated_date: '2026-12-21T10:16:56Z'
field_updated_at:
  status: '2026-12-21T10:16:56.047Z'
  assignee: '2026-12-21T10:01:32.321Z'
  content: '2026-12-21T10:16:56.047Z'
labels:
  - tooling
  - agent
milestone: m-4
dependencies: []
priority: medium
ordinal: 96000
workflow_history:
  - at: '2026-12-21T09:39:58Z'
    status: Ready
  - at: '2026-12-21T10:01:32Z'
    from: Go
    status: WIP
  - at: '2026-12-21T10:16:56Z'
    from: WIP
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Make the test suite and the pre-commit hook faster without dropping a test or a check.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-21 10:40 CET. Done: investigation only, nothing in the repo changed; tried in a throwaway copy on the container's own disk (deleted). Other sessions ran tests meanwhile, so the times are approximate.

Causes, measured:
- The worktree is a 9p mount of C: (98 % full): the same 13 tests of tests/test_diagnosis_device_page.py took 31 s there and 15 s on the container's disk, side by side, with nearly the same CPU time.
- `pytest -n auto` starts 4 workers on 8 threads: xdist counts physical cores when psutil is installed.
- tests/conftest.py `auto_enable_custom_integrations` (autouse) requests `enable_custom_integrations`, which pulls in `hass`: every pure text test boots Home Assistant. 1065 naming tests: 21 s -> 9 s without it.
- pytest_homeassistant/plugins.py sets the `sqlalchemy.engine` logger to INFO: WARNING takes about 25 % off the recorder tests.
- `make quick` (the pre-commit hook) runs its checks in sequence: over 44 s on the mount, about 19 s side by side; commit.py's lock makes other sessions wait for it.

Full suite on the container's disk: 7:26 before; 5:09 with hass on demand and `-n logical --dist loadfile`; 4:22 with the SQL log quiet and `--dist worksteal` too. 13294 passed, 1 skipped each time. Not timed on the mount.

The edits:
1. conftest.py: the fixture takes `request` and calls `request.getfixturevalue("enable_custom_integrations")` only if "hass" is in `request.fixturenames`; `logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)`.
2. Makefile `test`: `-n logical --dist worksteal`.
3. Makefile `quick`: the checks and the generators' --check side by side, each output kept and every failure reported.
4. Then `make check`.

Tried and rejected: recorder `commit_interval` 1 (5 tests of tests/test_move_with_history.py fail with SQLAlchemyError, frozen-clock tests get slower); asyncio `DEBUG_STACK_DEPTH` 1 (0 to 5 %).

Owed: doc/development.md's `make test` row (worker count, times). Moving the repo into a container volume is the maintainer's (uncommitted work and ignored folders .testdata/, config*/, tmp/ must move too).

Next step: the maintainer's go for edits 1 to 3, asked in the session. Uncommitted: this task file only.

2026-12-21 11:05 CET. The maintainer gave the go for edits 1 to 3 and dropped the container volume (too complicated). Done: tests/conftest.py, Makefile (quick, gen-check, lint, test), doc/development.md. make quick: 13 s on the mount, exit 2 and every failure listed with PY=false. Running: make check, log /tmp/perf/check.log (exit code in the session's background task output). Next step: gate green, then set AGENTS.md's make check duration from the measured time, commit those files and this task with commit.py, archive. Not changed: validate.yml still runs pytest -n auto --dist loadfile. Uncommitted: the three files and this task file.

2026-12-21 11:20 CET. Done: make check on the mount exit 0, 13390 passed, 1 skipped, 14:18 in all (pytest 13:45); no run from before the change on the mount to compare with. AGENTS.md's 6 to 30 minutes still holds.
<!-- SECTION:NOTES:END -->
