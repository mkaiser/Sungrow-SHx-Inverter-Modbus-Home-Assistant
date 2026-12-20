---
id: T-199
title: Export limit at clusters
status: Event
assignee: []
created_date: '2026-12-18T13:25:58Z'
updated_date: '2026-12-20T15:19:56Z'
field_updated_at:
  status: '2026-12-20T15:02:48.586Z'
  content: '2026-12-20T15:19:56.823Z'
labels:
  - integration
  - person
  - legacy-ids
milestone: m-4
dependencies: []
priority: medium
ordinal: 80000
requires:
  - "event: the capability test caps PV export at clusters, P023 above all (devices-wanted row 18)"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Give a cluster member the export limit (13074) back as a control once clusters are watched holding it on PV export.

The maintainer, 2026-12-20: until more tests are in, a cluster member gets the read-only sensor; the capability test goes on
measuring the limit, and what counts is a cap on PV export, not on a forced battery discharge. Evidence so far:
.wiki/wiki/entities/register-13074.md. Asked for in device-diagnosis/devices-wanted.md, row 18.

If it holds: remove `withheld_by` (scripts/generate/tables/writes.py), the sensor's `shown_under` and their notes in
doc/architecture.md, doc/scenes.md and doc/capability_tests.md. If it does not: they stay.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-20 15:52 CET (save): evidence re-read, the description overstates it. Export before/during/after, all at masters: swo14 run 1, from PV, 1250 W: 7641.5/1162/6117 W (held); swo14 run 2, forced discharge, a word of 125 stored as 125 W (the run divided by ten): 3748/3496.5/3703 W (not held); fwitten on P023, forced discharge, 1250 W: 5533.5/4281.5/5813 W (fell, not to the limit); ulfben on P023, forced discharge, 1250 W: 2539.5/2540.5/2531.5 W (no effect, the only clean 'ignored'). No slave's effect was measured. Proposed to the maintainer, no answer yet: keep the control, say in the user docs that in a cluster it may not hold while the battery is force-discharging, correct 'three cluster masters' in .wiki/wiki/entities/register-13074.md and here, then let this task wait for a 1250 W limit against PV export in daylight at a cluster on P023 (fwitten or ulfben); if that fails too, withhold it (WITHHELD_FROM). Nothing changed yet; uncommitted: this note.

2026-12-20 16:02 CET: decided by the maintainer and built: the number is withheld from a cluster member (33500 = 0xAA), the sensor takes its place; the mode switch (13087) stays. Found: the engine already caps PV export where the house exports over 1812 W (MIN_EXPORT_W) and discharges only otherwise. Open: a 'nothing happened' under a forced discharge counts as established (ledger.RANK, NO_EFFECT), so auto repeat does not come back for a sunny hour at such a cluster.

2026-12-20 16:12 CET: on the maintainer's word the export limit is two checks now, 'export power limit' (PV export over 1812 W) and 'export power limit under a discharge'; neither settles the other, older runs are sorted by their detail, so auto repeat comes back for a sunny hour. On PV export only Mike Grant, GalKar and swo14 are on record, no SH-RT on B001.

2026-12-20 16:13 CET (save): everything above is uncommitted in the shared tree, paths in tmp/t199.paths; the full gate runs on a copy in the worktree named in /tmp/t199.path, log /tmp/t199.gate.log (an earlier gate failed on two doc tests, both fixed). Next, when green: commit those paths and the new tests/test_export_limit_at_clusters.py with .agents/tools/commit.py, with an --append entry to .wiki/wiki/log.md (another session has uncommitted edits there, and in migration.py, doc/development.md and T-050 (Migration at production scale) are not ours); no push; git worktree remove. Open: an import limit that 'did nothing' at a cluster counts as settled, so it is not measured again when the owner switches backup mode off (T-090 (Import limit support)).

2026-12-20 16:19 CET: full gate green in the worktree; committed, not pushed. Next: the runs on PV export.
<!-- SECTION:NOTES:END -->
