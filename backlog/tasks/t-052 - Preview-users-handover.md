---
id: T-052
title: Preview users handover
status: Go
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-26T15:20:12Z'
field_updated_at:
  content: '2026-12-26T15:20:12.951Z'
labels:
  - release
  - agent
milestone: m-3
dependencies: []
priority: high
ordinal: 8000
requires:
  - "go: 2027-01-05, two weeks after the handover repair reached the mirror"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Hand the preview channel's users over to the release, then archive the preview.

**Decided (the maintainer, 2026-12-10): archive the preview.** Keeping the mirror alive to publish
`main`'s release tags was weighed and rejected. There is no automatic handover — the domain conflict
and the "still set up" refusal are HACS gates with no override, and no id-preserving route works across
two separate repositories — so every user does the five steps: delete the config entry, remove the
preview, download the main repository, restart, set it up again (`doc/maintainer_setup.md` §5,
`backlog/docs/doc-002`). History should survive (ids restored within 30 days); the options are asked again.

The work:
1. **A handover repair** on the preview install, raised once `main` carries the integration, naming and
   (where possible) deep-linking the five steps.
2. **Archive the mirror** at the release.
3. On `make marketplace`, once `main` carries the integration: check the five steps keep the ids and the
   history on a migrated install.

Version numbers in the Marketplace (was T-126 (Preview version numbers), archived 2026-12-10) need nothing:
the mirror is going away.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-10 ~15:50 CET: the maintainer decided to **archive the preview** (not keep the mirror). Reshaped from a Decision into release work depending on T-047 (Merge into main): a handover repair naming the five steps, then archive the mirror. Version numbers (was T-126 (Preview version numbers)) need nothing. Decision recorded in the release plan (doc-002).

2026-12-22 14:10 CET (save): step 1 done: the handover repair (preview_handover) is on proper-ha-integration 002a2a5, synced to the mirror at 13:20 CET; v1.0.0 is out from main. Left: archive the mirror (proposed: after a few days, so preview users take the update first), then check on make marketplace that the five steps keep the ids and the history. Uncommitted: this note.

2026-12-22 CET: scheduled with the maintainer for 2027-01-05. Why not sooner: the Marketplace stops checking an archived repository for updates (_raise_when_unusable() in repositories/base.py, common_update_data), so only users who updated before the archive get the repair; it checks a repository added from a link every 48 h. T-157 (Preview archive notice) is done: description, README with the five steps, sync disabled. Left: archive the preview repository, then check on make marketplace that the five steps keep the ids and the history.

2026-12-22 14:52 CET (save): owed in doc/maintainer_setup.md section 5, beside the other Marketplace source reads: an archived repository is refused at refresh (_raise_when_unusable() in repositories/base.py), so it is offered no update after archiving. Uncommitted: this note, the notes of T-048 (HACS catalog submission).

2026-12-22 15:58 CET: the owed line is written: doc/maintainer_setup.md section 5, Handing the channel's users over, says archiving ends the preview's updates (sources named, 48 h refresh checked in base.py); the section's stale lines (default branch the YAML package, type Integration) updated too.

2026-12-23 CET: the maintainer confirmed waiting the full two weeks (go: 2027-01-05) before archiving. Also owed when this closes: drop the preview sync step from the release skill (.agents/skills/release/SKILL.md step 6) and the sync.yml line in doc/maintainer_setup.md section 1; the sync is disabled already, so 1.0.2 skipped it.

2026-12-25 21:55 CET (save): bar12 (0.1.79), fwitten (0.1.69) and gerd (0.1.59) found on the preview; each updated in place to its last commit 62206c5 (0.1.88) and restarted, entries loaded, no unique id changed (raw note sites-preview-update-2026-12-25). Next: the five steps to main's 1.0.7 at each, bar12 first, once the maintainer gives the go; that run is this task's step 3 (ids and history kept). Owed: installing.md's five steps get a step zero (update the preview to its last commit first, so the entry migrations run and unique ids match); sungrow-install's Updating names the preview case; sungrow-influx-migration notes id_changes misses switches made before it existed (gerd). gerd's InfluxDB copy waits for credentials and a fresh InfluxDB backup; candidate pairs in the scratchpad /tmp/claude-sites/gerd-influx/pairs.json. Uncommitted: the raw note, its source page, legacy-id-adoption.md, index.md, log.md.

2026-12-25 23:21 (save): gerd's InfluxDB: a fresh backup of the add-on taken (pre-influx-copy-2026-12-25, 3.9 GB); the dry run waits for the credentials in the bind mount's gerd-influx.env. Gate running for the T-264 (Managed wallbox repair) commit (log /tmp/claude-sites/gate3.log). Skill fixes owed after gerd's copy: influx skill (id_changes from 0.1.72 only, derive the rest), influx_copy.py --pairs taking table lines and several files, sungrow-install Updating (preview), installing.md step zero.

2026-12-25 23:53 (save): T-264 (Managed wallbox repair) committed bccb417, unpushed. gerd's InfluxDB: dry run 189 series, 146.5 M points, no overlap, cut-offs 2026-11-24/25; total_pv_generation copied ok; battery_charging_power (1.1 M) running as the speed test (/tmp/claude-sites/gerd-influx/pair2.txt, mem2.txt); run from the devcontainer over the tunnel (no docker in gerd's SSH add-on); resume: same influx_copy.py command from /tmp/claude-sites/gerd-influx (plan file there), credentials read by /tmp/claude-sites/envload.py, never the shell. Skill fixes done, uncommitted until the copy ends (maintainer): skills/sungrow-influx-migration, skills/sungrow-install, scripts/helpers/influx_copy.py + tests, doc/installing.md, doc/maintainer_setup.md, wiki legacy-id-adoption and log.

2026-12-26 00:13 (save): the VPN copy was too slow (~480 points/s, ~85 h for the rest); the maintainer allowed python3 in gerd's SSH add-on: installed (apk, gone at the add-on's restart), influx_copy.py, pairs.json and the plan in /share/influx-copy, dry run there reads 189 series. The detached launch (--chunk-days 7 --write, credentials through stdin) was blocked by the permission check; waits for the maintainer to allow it. battery_charging_power stopped at about 869k of 1.12M, resumes. Commit of the skill and tool fixes blocked by another session's uncommitted battery edits (entity_names.md stale in the worktree); push after it. Five-step switch explained to the maintainer; waits for a go, bar12 first, diagnosis mode to read-only after re-adding, gerd's wallbox snapshot to be settled first.

2026-12-26 00:40 CET: step 3 measured on a real site: bar12 switched by the five steps over the API, 285 of 286 ids and the device areas back, statistics continuous (raw note bar12-preview-switch-2026-12-26). fwitten stopped before any change: its three entries were disabled by a user since 21:38; waits for the maintainer. gerd waits for the wallbox snapshot decision. installing.md and the install skill carry the lessons (address redacted in diagnostics, reconfigure holds it; options form wants every section; disabled entries; test history starts empty). Uncommitted.

2026-12-26 00:48 (save): fwitten ignored (maintainer: its Home Assistant instance moved; fwitten-ha.env points at the old one). gerd's copy: the first unpaced run on the host got InfluxDB killed for memory at 00:37:58 (HA lost 40 events); influx_copy.py now copies window by window (V1.copy_all, default 7-day windows, test added), resumed 00:47 with --pause 30 (watch /tmp/claude-sites/gerd-influx/watch2.log, log /share/influx-copy/copy.log on the host). Raw notes bar12-preview-switch-2026-12-26 and gerd-influx-copy-2026-12-26 (the latter to be completed with the result). Gate running for the commit of skills, docs, influx_copy.py and wiki.

2026-12-26 01:12 (save): gerd's copy resumed 01:02 on the host, paced, at the maintainer's word: --since 2023-11-01 --max-heap-mb 700 --pause 30 (influx_copy.py: no first-point queries with --since, heap guard from /debug/vars; 2 tests). ~1-1.5 min per window, heap ~400 MB, no kill so far; ~4 h. Watch: /tmp/claude-sites/gerd-influx/watch3.log; log /share/influx-copy/copy.log. Uncommitted: influx_copy.py, tests, skill, guide (with the result's raw note). 2d92791 committed, unpushed: waits for the maintainer's go.

2026-12-26 04:00 CET save: gerd's paced InfluxDB copy (on gerd's host, --since 2023-11-01 --max-heap-mb 700) wrote windows 2023-11 .. 2025-03-13 with no MISMATCH, 69 heap waits; then gerd's host ran out of memory and went down at ~03:45 (router answers, HA and SSH do not; needs a power cycle on site). Copy process is gone; plan file /share/influx-copy/influx_copy_plan.json allows a resume. Watchers stopped, tunnel down. Raw note .wiki/raw/gerd-influx-copy-host-down-2026-12-26.md written (uncommitted, no source page yet). Recommendation to maintainer: do not resume on this host (Grafana regex, buildtsi, or more memory first). Owed: skill/guide warning that --max-heap-mb guards InfluxDB's heap, not the host; uncommitted: scripts/helpers/influx_copy.py, tests/test_influx_copy.py, skills/sungrow-influx-migration/SKILL.md, doc/influx_migration_llm_guide.md, the raw note. 2d92791 unpushed. Next: when gerd's host is back, check InfluxDB, HA, and the add-on log; then commit after the gate, ask before pushing.

2026-12-26 08:12 CET save: committed a226c1f (influx_copy --since/--max-heap-mb, tests, skill+guide: Raspberry Pi 4 GB host went down, guard watches InfluxDB not the host; wiki raw note + source page). Gate green (14447 passed). 2d92791 and a226c1f unpushed, waiting for the maintainer's go. gerd's Pi down since ~03:45, needs a restart on site; then check InfluxDB, HA, add-on log. Nothing uncommitted of this task.

2026-12-26 08:40 CET save: 2d92791 and a226c1f pushed (main at a226c1f). Waiting: gerd's Pi restart on site, then check InfluxDB, HA, add-on log; gerd still on preview 0.1.88 (switch to main needs the go).

2026-12-26 11:05 CET save: fwitten (maintainer: old HA instance abandoned, InfluxDB migration may run there, but no Modbus to avoid interfering with his new production HA). Read-only check of the old instance: no InfluxDB (no influxdb integration, no add-on); the three sungrow_modbus entries are disabled by user (keep so); but core modbus (YAML package, 386 entities) and solvis_control (76) still try to connect, all failing since 2026-12-25 21:38 CET. Asked the maintainer where fwitten's InfluxDB is, and for a go to remove the YAML modbus: section and disable solvis_control there. Tunnel down. Nothing uncommitted.

2026-12-26 12:40 CET save: gerd switched from preview 0.1.88 to v1.0.8 via the API (backup HA-only without DB; stores copied to /share/preview-switch/; 337/344 ids same, 7 gone were unavailable before; options and wallbox area restored). Inverter diagnosis mode extended_auto_repeat with empty history: asked the maintainer whether to set read-only. fwitten: old instance has no InfluxDB, YAML modbus + solvis_control still retry; asked where its InfluxDB is and for a go to remove them. Uncommitted: skills/sungrow-influx-migration/SKILL.md (watch memory the whole copy), skills/sungrow-install/SKILL.md (carry snapshot, auto repeat question), .wiki/raw/gerd-influx-copy-finished-2026-12-26.md, .wiki/raw/gerd-preview-switch-2026-12-26.md, source pages/log/index, doc/influx_migration_llm_guide.md. Owed: check energy statistics continuity at gerd. Tunnel down.

2026-12-26 16:20 close: gerd on v1.0.8 (main), inverter diagnosis mode read_only (maintainer's call; switch back only with his go). Open: (1) check at gerd that the lifetime energy statistics continue without a step across the 12:06 switch, and look for gaps in HA's recorder/InfluxDB 03:45-11:43 when the Pi did not answer; (2) fwitten's old instance: no InfluxDB there, YAML modbus + solvis_control retry connecting; waiting for the maintainer on where its InfluxDB is and a go to remove them; (3) bar12 is on 1.0.7, 1.0.9 is out. Scratch snapshots of production data deleted.
<!-- SECTION:NOTES:END -->
