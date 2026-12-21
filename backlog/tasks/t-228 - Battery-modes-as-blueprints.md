---
id: T-228
title: Battery modes as blueprints
status: WIP
assignee:
  - '@claude'
created_date: '2026-12-21T08:45:54Z'
updated_date: '2026-12-21T12:44:45Z'
field_updated_at:
  status: '2026-12-21T08:46:15.570Z'
  assignee: '2026-12-21T08:46:15.570Z'
  content: '2026-12-21T12:44:45.576Z'
labels:
  - integration
  - agent
milestone: m-0
dependencies: []
priority: high
ordinal: 93000
workflow_history:
  - at: '2026-12-21T08:45:55Z'
    status: Ready
  - at: '2026-12-21T08:46:15Z'
    from: Ready
    status: WIP
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Replace the YAML users copy from scenes.md and integration_help.md by blueprints the integration carries, and offer the scripts made from them on the dashboard's Controls view.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-21 10:35 CET: built. Four blueprints, modes.py (copied only on an administrator's press, refreshed while unchanged), two websocket commands, the Modes section in Controls, docs. Differs from the plan: a write is judged by the integration's acceptance, not by reading back, because a WiNet-S reads old values for minutes. In a browser against the simulator: Add, lock, every mode's values, the timed ends, hold to edit, German on a phone. That run found a folder listed on the event loop and tiles reading Off under No feed-in; hassfest found `blueprint` missing from after_dependencies. All fixed.
Left: each mode once on real hardware, ending in self-consumption; import one blueprint by its link after the push; then drop 'Run on the simulator so far' from doc/scenes.md. Follow-up filed: T-230 (Export scale at zero).

2026-12-21 11:00 CET: `make check` green (13382 passed), hassfest green, committed, not pushed. Next: the push, then what is left above.

2026-12-21 11:35 CET: run on the maintainer's SH10RT (P020, own LAN port): all six modes and bypass at the first press, timed ends by themselves, every setting restored (.wiki/raw/mkaiser-blueprint-modes-2026-12-21.md). Left: import one blueprint by its link after the push. Untested on hardware: Grid import limit, Negative export price, a WiNet-S.

2026-12-21 11:38 CET: the hardware run and the SH25T ingest of T-061 (Ingest new diagnoses) are one batch: `make check` runs in the background (log /tmp/check-mine.log, ends with 'exit N') and commits the batch itself when green (message /tmp/msgg, paths /tmp/pg2). Next: if red, fix and commit; then ask the maintainer about the push, which also carries commits of another session. The replies to Maximo101, adelinchristian, Korsberg and oligraf wait in tmp/replies.md for the maintainer to post. Resume: `tail -3 /tmp/check-mine.log; git status --short; git log --oneline @{u}..HEAD`.

2026-12-21 11:50 CET: the batch is committed (92f204b, gate green, 13461 passed). Nothing pushed: 12 commits wait, up to df8bfd7, three of them from other sessions; the maintainer has been asked and has not answered. Next, after a yes: push proper-ha-integration, then import one blueprint by its link. Resume: `git log --oneline @{u}..HEAD`.

2026-12-21 13:44 CET: released with 0.1.84 (0.1.83 failed in CI, never published); all four blueprints import by their link from GitHub (Home Assistant's own importer). Left: hardware runs of Grid import limit and Negative export price, and any mode through a WiNet-S.
<!-- SECTION:NOTES:END -->
