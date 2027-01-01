---
id: T-360
title: Read framing section
status: WIP
assignee:
  - '@session-read-framing'
created_date: '2026-12-31T17:07:21Z'
updated_date: '2027-01-01T15:59:23Z'
field_updated_at:
  content: '2027-01-01T15:59:23.386Z'
labels:
  - diagnosis
  - agent
  - firmware
milestone: m-0
dependencies: []
priority: high
type: feature
ordinal: 210000
workflow_history:
  - at: '2026-12-31T17:07:21Z'
    status: WIP
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Add a read-only read_framing section to every diagnosis taken through a communication module: each holding word that answered in the dump's blocks read again alone, the differences re-checked once, so a WiNet-S2 (the MG's only path) shows whether it answers by a read's first register as the WiNet-S does. T-357 (WiNet-S2 forced-charging read) waits on its result. Holding only, read only; over a cable not taken. Schema 36, so the release carrying it is 1.2.0.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-31 18:18 CET: built. `src/sungrow_modbus/read_framing.py` (wanted: a dump and 6100 refused; async_compare: each answered holding word alone, a difference re-read as block and word, differs / moved / lost by register number, a 180 s budget; published: drops what the published dump masks), Step.READ_FRAMING after the dump in `diagnosis.py`, both producers (Home Assistant's step text, the terminal's progress bar and line), `diagnosis_summary.py`'s line, reference.md's *Read framing* and schema 36, wanted item 17, the WiNet-S wiki row. Tests `tests/test_read_framing.py` and the collector order in `tests/test_diagnosis_api.py`. Next: a terminal diagnosis at bar12 through its WiNet-S (agent-live, read only, with the maintainer's go) should reproduce the 2026-12-19 single-read list as differs, and give the minutes it adds; then a beta, and the MG6RL owner's diagnosis on it settles T-357 (WiNet-S2 forced-charging read).

2026-12-31 18:42 CET: save. Committed with the gate green (16272 passed), not pushed. Waiting on the maintainer's go for the bar12 read-only run.

2026-12-31 22:17 CET: the maintainer gave the go for the read-only run at bar12 through its WiNet-S. Not run: the one tunnel is on gerd's site for T-353 (Gerd backup download), chunk 59 of 263, done about 2027-01-01 23:30 CET. Run it then, or in a pause of the download the maintainer agrees to.

2026-12-31 22:35 CET: run at bar12 through its WiNet-S, 22:24-22:32, read only, in a pause of T-353 (Gerd backup download) agreed with its session; tunnel and download restored 22:34. The section works: 487 of 487 compared, 9 differ, repeated with the same 9, 84 s. The expected 18 of 2026-12-19 did not all come back: nine, the charge window among them, agree now, so the dongle's copy is refreshed at times and an empty list clears nothing (reference.md, the docstring and the WiNet-S page say so). Next: a beta, then the MG6RL owner's diagnosis on it.

2026-12-31 22:42 CET (save): all committed (b7c533b, gate green, 16290 passed); eight commits on main unpushed, 2f195c9 of them another session's, waiting for the maintainer's go. A push also shows wanted item 17's "From 1.2.0" in the diagnosis issue before 1.2.0 is out. Next, on the maintainer's go: T-355 (Forced discharge settling) and T-356 (Charge ceiling recovery wait), then a 1.2.0 beta (skill release). Uncommitted: this note.

2027-01-01 00:06 CET (save): 1.2.0b1 is prepared and committed (983e2bd; gate green with 16316 passed, hassfest clean, wheel built), not tagged and not pushed: 13 commits wait for the maintainer's go, 2f195c9 of them another session's. It carries the read comparison. Release note in tmp/note-1.2.0b1.txt, replies in tmp/replies.md. Next, on the go: tag v1.2.0b1, push with the tag, send the maintainer the run's link for the pypi approval, then make pin-check.

2027-01-01 02:01 CET: v1.2.0b1 tagged and pushed on the maintainer's go (main at 983e2bd); the release run waits for the pypi approval. The comparison tried at gerd on the maintainer's word, read only, through gerd's Modbus proxy, stand-in matched: no result for the dongle. Gerd's Pi was overloaded (6 to 8 s to accept a connection, the router behind the same tunnel 0.02 s; T-353 (Gerd backup download) was running), and single reads through the dongle timed out at 10 s. Over the cable the comparison stopped at its 180 s budget after 48 of 485 words and said so (not_reached): none differed, 5 lost, the clock moved. Next: repeat with the download paused, if the maintainer agrees; then the maintainer's own inverter, which has no dongle, as a cable control.

2027-01-01 02:02 CET: correction to the note before: gerd's Pi is not overloaded. T-353 (Gerd backup download)'s session read it at 02:01: load 0.24, 95 % idle. Most likely the thin link between the router and the Pi (about 60 KB/s) is kept full by the download; a pause would show it. Waiting for the maintainer's answer on a 15-minute pause.

2027-01-01 02:22 CET: 1.2.0b1 is published (pre-release on GitHub and PyPI, pin-check clean). The comparison ran at gerd with the cable beside the WiNet-S, and at the maintainer's inverter on its LAN port, read only, in a pause of T-353 (Gerd backup download). Over a cable none of 487 differ at either; through gerd's WiNet-S the same eight as on 2026-12-19 read 0 alone and the cable holds the block's word at each. Two faults of the section: the 180 s budget ended after 474 of 487 (two of the eight were in the rest), and 5038, a value that moves, was called differs. Proposed for the next beta: a 300 s budget, and the block read once more after the second single read. Still wanted: a WiNet-S2.

2027-01-01 02:42 CET (save): the findings are committed (88d365c, which also took another session's wiki lines along; their files followed in 4d5f2aa, wiki tests green), not pushed. The two fixes to the comparison (300 s budget, one more block read) wait for the maintainer's yes; the replies for the 1.2.0b1 testers are ready in tmp/replies.md for the maintainer to post.

2027-01-01 03:12 CET (save): 1.2.0b1's progress bar runs far past 100 % while the comparison reads through a WiNet-S (597 % in a test; display only). Fixed in 0dfb566 by another session's code review, not pushed. Proposed to the maintainer: a 1.2.0b2 with it, the 300 s budget and one more block read; waiting for the yes.

2027-01-01 09:12 CET: the two fixes are written: a 300 s budget, and a difference is read again twice (block and single) before it is called one; gerd's 5038 readings are a test. 1.2.0b2 is set and built with them and the code review's commits; the gate runs. First WiNet-S2 results are in (T-357 (WiNet-S2 forced-charging read)).

2027-01-01 09:19 CET (save): 1.2.0b2 is committed (ccff2b9 the fixes, db45879 the version; gate green with 16404 passed, hassfest clean, wheel built), not tagged and not pushed: 27 commits, most of them the code review round's, wait for the maintainer's go. Release note in tmp/note-1.2.0b2.txt, replies in tmp/replies.md. Next, on the go: tag v1.2.0b2, push with the tag, send the run's link for the pypi approval, then make pin-check.

2027-01-01 12:43 CET (save): main at 93fe127 passes the gate (16598 passed) and hassfest as 1.2.0b2; 38 commits unpushed, no tag. Asked the maintainer: wait for another session's uncommitted T-357 (WiNet-S2 forced-charging read), T-371 (Discharge need at rating), T-372 (Ctrl+C at a prompt) and T-374 (Store failure label), or tag now. The release note is rewritten in the maintainer's three parts (tmp/note-1.2.0b2.txt), and the format is in the release skill's step 3, uncommitted: the hook's format check fails on the worktree while that session edits. If we wait: add the four tasks to the note, then gate, build and hassfest again.

2027-01-01 13:15 CET: the first two documents carrying read_framing from an owner are ingested (MG6RL master and slave, T-061 (Ingest new diagnoses)). Uncommitted: nothing of this task.

2027-01-01 13:36 CET: the release is on hold until the outstanding work is done, by the maintainer's word; then they are asked before any tag or push. In since: T-357 (WiNet-S2 forced-charging read), T-371 (Discharge need at rating), T-372 (Ctrl+C at a prompt), T-374 (Store failure label), T-347 (Second battery pack); T-321 (K family silent block), T-376 (Dead KeyError catch) and T-377 (HA store swallows failure) wait for the gate (/tmp/gate7.log). Release note and drafts name them all.

2027-01-01 13:44 CET: all outstanding work is committed (T-321 (K family silent block) and T-377 (HA store swallows failure) last); the gate, the build and hassfest run on the committed tree (/tmp/gate8.log, /tmp/build8.log, /tmp/hassfest8.log). Then ask the maintainer.

2027-01-01 16:59 CET: done. The section ran at bar12, at gerd with the cable beside the WiNet-S, over the maintainer's cable, and in two owners' documents through a WiNet-S2; its result settled T-357 (WiNet-S2 forced-charging read).
<!-- SECTION:NOTES:END -->
