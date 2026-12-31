---
id: T-360
title: Read framing section
status: WIP
assignee:
  - '@session-read-framing'
created_date: '2026-12-31T17:07:21Z'
updated_date: '2026-12-31T21:42:37Z'
field_updated_at:
  content: '2026-12-31T21:42:37.112Z'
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
<!-- SECTION:NOTES:END -->
