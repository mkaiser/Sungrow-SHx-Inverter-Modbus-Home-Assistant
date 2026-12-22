---
id: T-228
title: Battery modes as blueprints
status: WIP
assignee:
  - '@claude'
created_date: '2026-12-21T08:45:54Z'
updated_date: '2026-12-22T10:56:06Z'
field_updated_at:
  status: '2026-12-21T08:46:15.570Z'
  assignee: '2026-12-21T08:46:15.570Z'
  content: '2026-12-22T10:56:06.520Z'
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

2026-12-22 11:05 CET: run on the maintainer's SH10RT from config-real (.wiki/raw/mkaiser-blueprint-import-limit-export-price-2026-12-22.md): Grid import limit 1000 W held about 1 kW under a 4500 W charge; Negative export price, no feed-in: export to 0 and back within 15 s; stop: Key stop and back to Running in 3 min 18 s. Found and fixed: the start guard knew only 'stop', so an inverter left in Key stop was not started at a start of Home Assistant (blueprint + test_a_start_of_home_assistant_starts_an_inverter_left_in_key_stop); the fix run again on hardware through a start: started. Open question for the maintainer: at a start with the price above the threshold, no feed-in switches feed-in limitation on at its maximum where the owner had it off. Left: any mode through a WiNet-S (needs a contributor). Uncommitted: the blueprint, tests/test_blueprints.py, the raw note and wiki pages; next: make check, commit; the fix reaches users with the next release.

2026-12-22 11:05 CET: make check (log /tmp/t228/check.log): pytest, ruff, mypy, gen-check green; red only on backlog-check, which flags another session's uncommitted edit of t-047 (Merge into main), line 43 names a task without its brief. Next: commit the fix with python3 .agents/tools/commit.py -- custom_components/sungrow_modbus/blueprints/automation/negative_export_price.yaml tests/test_blueprints.py .wiki/raw/mkaiser-blueprint-import-limit-export-price-2026-12-22.md .wiki/wiki/sources/mkaiser-blueprint-import-limit-export-price-2026-12-22-summary.md .wiki/wiki/entities/installation-mkaiser.md .wiki/wiki/entities/register-13000.md .wiki/wiki/index.md .wiki/wiki/log.md 'backlog/tasks/t-228 - Battery-modes-as-blueprints.md'; then ask about the push and a release.

2026-12-22 11:50 CET, session closed: committed the guard fix, its test and the wiki ingest. The WiNet-S runs moved to T-246 (WiNet-S blueprint runs). Left here only the maintainer's decision: should no feed-in, at a start of Home Assistant with the price above the threshold, leave a switched-off feed-in limitation alone instead of switching it on at the maximum? Then archive. Not pushed; the fix reaches users with the next release.

2026-12-22 12:00 CET: decided with the maintainer: above the threshold, no feed-in leaves a switched-off feed-in limitation alone while the normal limit is at or above the inverter's maximum (blueprint, two tests, doc/scenes.md's hardware note brought up to date). Done; the WiNet-S runs are T-246 (WiNet-S blueprint runs).
<!-- SECTION:NOTES:END -->
