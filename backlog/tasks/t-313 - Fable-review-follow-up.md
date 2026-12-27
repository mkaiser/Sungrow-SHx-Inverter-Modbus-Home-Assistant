---
id: T-313
title: Fable review follow-up
status: Ready
assignee: []
created_date: '2026-12-27T14:23:21Z'
labels:
  - integration
  - agent
milestone: m-0
dependencies: []
priority: high
ordinal: 127000
workflow_history:
  - at: '2026-12-27T14:23:21Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Work off what the complete code and doc review of 2026-12-27 left open: its 37 tasks, the audit rows and the steps after them.

The review ran under T-127 (Code review round), T-128 (Doc review round) and T-132 (Backlog audit); its fixes are on main, pushed (f7c8cfa). Every task it filed is a part of this one (parent_task_id) and keeps its own status. Start a session here: read this body, then python3 backlog/tools/next.py.

Steps, in order:
1. Look at the Validate run of the push: the workflow changes of the review (release.yml, validate.yml, testpypi.yml, diagnosis-issue.yml) ran there for the first time.
2. The four high-stakes decisions, with the maintainer:
   - T-294 (Restore under closed link). Proposed: first a test that closes the connection under a restore, then unload waits for the run.
   - T-297 (Recorder silence at claim). Proposed: the flow shows the id question when the recorder has not answered, whichever setup option is chosen.
   - T-304 (Release publishing guards). Repository settings, the maintainer's hands: a tag ruleset for v*, the pypi environment restricted to tags.
   - T-309 (Privacy guards reach). Cheapest gain: both guards in the pre-commit hook over the staged files.
3. Settle and apply the rows in the notes of T-132 (Backlog audit): two merges, seven rewrites, the dependency changes; then derive.py and its due date.
4. T-061 (Ingest new diagnoses), due 2026-12-27, not run in the review.
5. The parts in Next, an agent can start each: T-272 (PV power below 5017) and T-275 (Pack timeout after reset) are older and not parts; then T-286 (Lost reads as samples), T-299 (Cluster store before refusal), T-306 (Measured transport first), T-282 (One-shot serial word mask), T-284 (mDNS browse blocks loop), T-283 (Block test timeout evidence), T-293 (Diagnosis script exits), T-296 (Capability test drivers), T-300 (Options flow double work), T-279 (Device package duplication), T-303 (Entity platform repetition), T-310 (Test suite duplicates), T-312 (Wallbox 21364 echo; real hardware).
6. The other Decision parts, with the maintainer: T-276 (Export limit map scale), T-277 (Managed restore by touched), T-278 (Wallbox fallback step), T-280 (Meter label on zero), T-281 (Serial stand-in strength), T-285 (Schema history comment), T-287 (Restart after failed run), T-288 (Documented engine and dongles), T-289 (Documented ledger revisions), T-290 (Running guard everywhere), T-291 (Capability test leftovers), T-292 (Second Ctrl+C in restore), T-295 (Simulator runs from HA), T-298 (Lost reads at setup), T-301 (Site totals membership step), T-302 (Half-applied entity writes), T-305 (Dev tooling pins), T-307 (InfluxDB helper recipes), T-308 (Shipped names check), T-311 (Preview mirror leftovers).
7. A release when the fixes should reach users (skill release): the blueprints' second-inverter ids, the moved microinverter entry and the diagnostics download without the host come only with one. The diagnosis scripts' fixes need no new wheel.
8. Issue #824: its fix is released in 1.0.7 and the issue is open. Draft a reply or a closing note; the maintainer posts it.

Unverified from the review, to keep in mind: no test covers a wallbox answering 0x04 once to a stop or start; the 1.x importer's behaviour behind the InfluxDB guide's warning is read from InfluxDB's source, not run; the restore under a closed connection is read from Home Assistant's source, not reproduced.

Archive this task after its last part.
<!-- SECTION:DESCRIPTION:END -->
