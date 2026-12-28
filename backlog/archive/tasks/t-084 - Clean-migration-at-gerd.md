---
id: T-084
title: Clean migration at gerd
status: Done
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-28T16:19:06Z'
field_updated_at:
  content: '2026-12-28T16:19:06.583Z'
  status: '2026-12-28T16:19:06.583Z'
labels:
  - migration
  - agent-live
  - legacy-ids
milestone: m-4
dependencies: []
priority: medium
ordinal: 4000
workflow_history:
  - at: '2026-12-28T16:19:06Z'
    from: Hands
    status: Done
requires:
  - "hands: a full backup at gerd's and his consent"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Say what a clean migration of gerd's installation from the YAML package's history still asks for, or close.

Done on 2026-12-26, on the wiki (sources gerd-preview-switch-2026-12-26 and gerd-influx-copy-2026-12-26): his id switch (337 of 344 ids back; the managed wallbox's repair for the phase setpoint 21204 stays open) and the InfluxDB copy (all 158 groups ok).

*Needs*: the maintainer's word on what is left; for anything further a full backup and gerd's consent.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
**A clean migration at gerd's**

His installation grew through every preview, so a fresh one from the YAML package's history, the package stopped
first, shows what a first-time user gets. It touches his production history. His installation is on
device-scoped ids since 2026-11-25 (`.wiki/wiki/sources/gerd-entity-id-switch-2026-11-25-summary.md`).

Needs: a plan of the steps, a full backup and his consent.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
- 2026-11-28: moved here from `Todo.md`'s entry; nothing started.

2026-12-28 10:07 CET: the maintainer's word (2026-12-28): do it properly at his site over the VPN, and after the next release, not before. Started and stopped the same morning: tunnel up, host proven by its SSH key, registries copied to the scratchpad and deleted again unread, tunnel down; nothing changed at his site. Next, after the release: read-only inventory (entries, the 7 ids not back, the open wallbox repair, the stopped YAML package and what history its ids hold), then a plan of the steps for the maintainer; a full backup and his consent before any change.

2026-12-28 12:12 CET: read-only inventory after the release, over the VPN (host proven by its SSH key; registries and API lists in the scratchpad /tmp/gerd, nothing of them in the repo; tunnel down again). The installation runs 1.0.8 with two entries (inverter, wallbox) on device-scoped ids; the YAML package is switched off and no modbus- or template-platform entity is left; no entity of the integration is orphaned. Statistics: the integration's current ids carry the long history; 70 series are left under YAML ids with no entity behind them, nearly all of readings the integration shows in another form (raw states, the monthly and yearly sensors, settings that became numbers) or stale duplicates of series the current ids hold in full; one daily series has its months before the first preview under the old id only. Active repairs of the integration: the id-change notice and the wallbox test's leftover (the phase setpoint; 1.0.9 changed that repair). Proposed to the maintainer: (a) update his installation to 1.0.10 and see the wallbox repair clear; (b) offer him to delete the 70 orphaned series in Developer tools, Statistics; (c) run the first-time-user migration on a restored copy of a backup in the dev container, not on his production; then close. Each of (a) and (b) is a change at his site: asking, and for (b) a backup. Waiting on the maintainer's choice.

2026-12-28 12:33 CET: the maintainer's word: update his installation to 1.0.10, delete the orphaned series, run the first-time migration on a copy of a backup, then close. Full backup made at 12:19 and checked: it holds the recorder's database (MariaDB add-on, the statistics tables). Running: read-only export of the 70 series, to see which hold hours no current entity has, before anything is deleted. T-317 (Full LAN address): the issue text needed nothing, the workflow writes it from device-diagnosis/diagnosis-issue.md. The exec-bit gap reported for the template was wrong: precommit.sh is 100644 on purpose, commit.py's part is fixed in template v0.30.1, which comes with T-130 (Method and tool updates).

2026-12-28 13:07 CET: his installation updated to 1.0.10 and restarted: every entity id as before, none newly unavailable. The orphaned series deleted, 69 of 70, after checking day by day that the ones with a current counterpart are held in full there; the current series are unchanged. One is kept and needs the maintainer's word: the old daily consumption series holds two years no current entity has. Trap: recorder/clear_statistics answers 'timed out' after some seconds while the recorder goes on deleting; watch recorder/info's backlog and the statistic ids, never send it again (here it took about six minutes, nothing lost). The wallbox repair is still listed after the update; its leftover names only the two registers the managing inverter owns, so by the code of 1.0.10 confirming it writes nothing and closes it: not confirmed yet. The site's LAN drops the Home Assistant host now and then (its own log, before the update too). Running: a resumable copy of the backup taken just before the integration went in (/tmp/gerd/copy.sh, log copy.log, about 90 min, checksums at the end), for the trial migration in the dev container (MariaDB installed there with apt). The tunnel stays up for it. Next: restore the copy, run it with 1.0.10 against the simulator, check adoption and statistics, delete the copy, tunnel down, close.

2026-12-28 13:38 CET: confirming the wallbox repair failed on 1.0.10, nothing written: T-323 (Wallbox run link); it needs the fixed release at his installation, then the confirmation again, with the maintainer's leave. The one-time leave for the call is spent. The copy of the November backup runs (/tmp/gerd/copy.sh, resumable, log /tmp/gerd/copy.log, 'finished' at the end; the config part verified, the database at 76 of 465 MB); the tunnel sg-gerd is up for it and comes down after it. Then: restore into the container's mariadb-server, Home Assistant with the integration against scripts/dev/simulate.sh, compare ids and statistics in the scratchpad only, delete /tmp/gerd, close.

2026-12-28 14:21 CET: backup copy for the trial migration still running (/tmp/gerd/copy.sh, resumable, log /tmp/gerd/copy.log), database at 150 of 465 MB; tunnel stays up until it says finished, then down.

2026-12-28 17:05 CET: at his site, with the maintainer's yes: the older years of the daily consumption, left under the old id since November, are joined onto the current sensor with a running sum rebuilt from the daily values; compared (every older day there, nothing of before changed), then the old series deleted. Trap: an import over a site link that drops is sent in small, resumable pieces; the same rows twice do no harm.

2026-12-28 17:05 CET: the trial as a first-time user, on a copy of the backup from before the integration (its own MariaDB version, no config entries, the package not loaded, 1.0.11 against the simulator, every question left at its default): every series the integration takes over arrived in full under its new id, none shortened, none lost, no error in the log. Found: where the package itself had changed an entity's id at an update, the series of before that update stays behind under the plain id, and nothing tells the owner: T-329 (Split YAML history). Copy, database and trial deleted, tunnel down; the helper scripts without data are in /tmp/gerd-tools.

2026-12-28 17:05 CET: left: 1.0.11 at his site and the wallbox repair confirmed there, with the maintainer's leave (T-323 (Wallbox run link)); then close.

2026-12-28 17:04 CET: before the next push, b2a4394 is merged with 92148f5 (its version of this task holds counts from his system that are not to be published); other sessions' commits lie between them, so tell those sessions first. Asked, not answered: 1.0.11 with a restart at his site, then the wallbox repair confirmed. Uncommitted: this note.

2026-12-28 17:19 CET: 1.0.11 at his site, the wallbox repair closed; tunnel down, helper scripts deleted. Left to him: the notice about changed ids in Settings, Repairs, which he can confirm.
<!-- SECTION:NOTES:END -->
