---
id: T-235
title: Slow forced charge
status: Verify
assignee: []
created_date: '2026-12-21T12:56:18Z'
updated_date: '2026-12-27T22:14:42Z'
field_updated_at:
  status: '2026-12-21T12:56:36.282Z'
  content: '2026-12-27T22:14:42.866Z'
labels:
  - capability-test
  - agent
milestone: m-0
dependencies: []
priority: high
ordinal: 98000
workflow_history:
  - at: '2026-12-21T12:56:18Z'
    status: Ready
  - at: '2026-12-21T12:56:36Z'
    from: Ready
    status: Verify
requires:
  - "event: a forced charge from a discharging battery on an SH-T on P071, on the release that carries this"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
The capability test's forced charge and discharge wait for the battery and read the command back before they say that nothing happened.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-21 CET: found in oligraf's SH25T run (.wiki/wiki/sources/sh25t-b000v000p071-3p-oliver-graf-anon-11291759090-battery-sbh400-meter-direct-lan-2-summary.md): 0 W from 8 to 28 s after a 1250 W forced charge, filed as NO_EFFECT, which is never asked again. Built: FORCED_START_WAIT (60 s), 13050 and 13051 read back before NO_EFFECT, revisions forced charge 3 and forced discharge 4, so every house measures both once more. Tests in tests/test_capability_test_judging.py, on mocks only. Whether the battery is slow or the command was lost is open; the next such run says which. Not pushed, not released.

2026-12-21 14:21 CET: committed (0347438; also 192bc9d, bdebfa7 and a23e57f, all local). The maintainer gave the go to push and release 0.1.85 once the gate passes, with the fixes of T-230 (Export scale at zero) and T-232 (Absent settings readable), both archived. Uncommitted: those fixes, the version bump, wiki pages. Running: make ci in the fresh venv /tmp/civenv (/tmp/ci.log) and make hassfest (/tmp/hassfest.log). Next: commit the fixes, commit 'Release 0.1.85', tag v0.1.85 with /tmp/tag.txt, push with tags, watch release.yml, make pin-check, sync.yml of the preview mirror. The draft in tmp/replies.md already says 0.1.85.

2026-12-21 CET: 0.1.85 is tagged and pushed (bac85db). Nothing is running or uncommitted but this note. Next: oligraf's run on 0.1.85, asked for in tmp/replies.md, which the maintainer posts.

2026-12-21 15:14 CET (close): oligraf is asked for the run on #786; no answer yet.

2026-12-22 15:40 CET: investigated with the maintainer. No new run from oligraf since 0.1.85 (#786). Reviewed the fix in 1.0.0: wait and read-back sound (signs per direction, undo in finally, wait only after the effect budget check). One gap fixed: a failed read of 13050 or 13051 (None) let NO_EFFECT stand; now 'could not tell', detail 'the command could not be read back'. Test: test_a_forced_charge_whose_command_could_not_be_read_is_asked_again. No revision raise: no recorded run has a failed read-back (the only standing-command NO_EFFECT, peter-sm 26 and 27, read both words, and is T-241 (Forced charge while starting)'s inverter in Starting). Ships with the next release. Still waits on oligraf's run.

2026-12-22 15:55 CET (save): the read-back fix is committed (79de005), not pushed; the push waits for the maintainer's go. Nothing running. Next: push, then oligraf's run on the release that carries it. Uncommitted: this note.

2026-12-27 23:15 CET (T-061 (Ingest new diagnoses) run): oligraf's run on 1.0.9 arrived (#786, wiki source `sh25t-b000v000p071-3p-oliver-graf-anon-11291759090-battery-sbh400-meter-rs485-summary`). Forced charge 1249.5 W and forced discharge 1249 W for 1250 W asked, both *did as told*, but each started from a battery charging about 1500 W, not from a discharging one, so the event this task waits on (a forced charge from a discharging battery on P071) has not happened; the wait-and-read-back path was not exercised. Uncommitted: this note.
<!-- SECTION:NOTES:END -->
