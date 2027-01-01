---
id: T-353
title: Gerd backup download
status: Ready
assignee: []
created_date: '2026-12-30T22:32:45Z'
updated_date: '2027-01-01T15:48:46Z'
field_updated_at:
  content: '2027-01-01T15:48:46.341Z'
labels:
  - migration
  - agent-live
milestone: m-0
dependencies: []
priority: medium
ordinal: 204000
workflow_history:
  - at: '2026-12-30T22:32:46Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Download gerd's full Home Assistant backup (full-2026-12-31, slug 2d131a3c, 6.87 GB, unencrypted, HA 2026.12.4, all folders and add-ons) to this container over his WireGuard tunnel in 25 MiB chunks, join it and verify its sha256 against the Pi's.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Once the new backup is verified, the old snapshots tmp/gerd-backup-ha/ and tmp/gerd-upgrade-2026-11-25/ (about 8.5 GB, from before the migration of 2026-11-22..25) are deleted
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-30 23:32 CET (save): running. Tunnel up in the container (sudo ~/.claude/sungrow/vpn.sh up gerd; host must be off gerd's VPN). Fetch: PAR=4 /home/vscode/gerd-backup-tools/fetch.sh (SSH dd from the Pi's /backup, 25 MiB chunks, 5 retries each, finished chunks skipped on rerun), log /home/vscode/gerd-backup/fetch.log, chunks in /home/vscode/gerd-backup/chunks (1/263 done at save). Container disk, not the workspace (C: has 1.3 GB free); lost on rebuild. Measured 64 KB/s with 1 or 4 streams, so about 29 h in all; the limit is the router-to-Pi hop (raw note gerd-remote-throughput-2026-12-30). Next: when done, cat chunks in order, compare sha256 with sha256sum run on the Pi, then vpn.sh down. Resume after a crash: tunnel up, rerun fetch.sh. Uncommitted: this task.

2026-12-31 07:38 CET: Pi unreachable over SSH 02:09-04:10 CET (tunnel handshakes kept coming), 42 chunks (0021-0063) used up their retries; 49/263 done. Maintainer: one stream only. The 4-stream dispatcher stopped, its 4 in-flight chunks finish on their own; /home/vscode/gerd-backup-tools/resume1.sh then runs PAR=1 fetch.sh (gaps first, then the rest), same log. Resume after a crash: PAR=1 fetch.sh.

2026-12-31 07:59 CET (save): 53/263 chunks; one-stream pass running (resume1.sh -> PAR=1 fetch.sh), log /home/vscode/gerd-backup/fetch.log. Next and resume as above. Uncommitted: this task.

2026-12-31 08:57 CET: paused on the maintainer's go so bar12's tunnel could come up (1.1.0b1 installed there, extended run with the clock test started 08:57 CET). 60 finished chunks kept, .tmp removed; restart fetch.sh with PAR=1 after gerd's tunnel is back.

2026-12-31 08:59 CET (save): paused, 60/263 chunks. At 08:54 another session stopped the fetch for bar12 with the maintainer's go and switched the container's tunnel to sg-bar12. Resume once bar12 is free: sudo ~/.claude/sungrow/vpn.sh up gerd, handshake, then PAR=1 /home/vscode/gerd-backup-tools/fetch.sh (skips finished chunks). Uncommitted: this task.

2026-12-31 09:24 CET: gerd's tunnel is back up, but the download stays paused while gerd's extended run (1.1.0b1, started 09:17 CET) talks to the inverter; restart fetch.sh (PAR=1) after it.

2026-12-31 09:54 CET: gerd's extended run done; fetch.sh restarted at 09:38 CET (PAR=1, setsid, appending to fetch.log); 61 chunks done.

2026-12-31 11:29 CET (save): running again, 75/263 chunks; another session restarted PAR=1 fetch.sh at about 09:31 CET after bar12 and put the tunnel back on sg-gerd. Maintainer wants an hourly report: session cron job at :23 reports, restarts the fetch only if sg-gerd is up and nobody paused it, and at 263 joins the chunks into /home/vscode/gerd-backup/full_after_1_0_13b2.tar and compares sha256 with the Pi's; the tunnel stays up until the maintainer says. Uncommitted: this task.

2026-12-31 14:39 CET: the container was rebuilt at about 13:54 CET; /home/vscode/gerd-backup (chunks, fetch.log) and /home/vscode/gerd-backup-tools (fetch.sh, resume1.sh) are gone, no fetch running, no tunnel up. ~/.claude/sungrow/vpn.sh survived. A restart starts from chunk 0 and needs fetch.sh rewritten; waiting on the maintainer's go. Uncommitted: this task.

2026-12-31 14:43 CET (save): the container restarted at about 13:52 CET; fetch.sh and the hourly report job are gone, tunnel state unknown. 75+ chunks kept in /home/vscode/gerd-backup/chunks if the container disk survived. Resume: sudo ~/.claude/sungrow/vpn.sh up gerd, handshake, then PAR=1 /home/vscode/gerd-backup-tools/fetch.sh; re-arm the :23 report job. Uncommitted: this task.

2026-12-31 14:50 CET (tmp cleanup session): the maintainer decided that the two old snapshots tmp/gerd-backup-ha/ (4.2 GB) and tmp/gerd-upgrade-2026-11-25/ (4.3 GB) are to be deleted by this task's session, once full_after_1_0_13b2 is downloaded, joined and its checksum matches the Pi's. Until then they stay.

2026-12-31 14:53 CET: on the maintainer's word, a new unencrypted full backup instead of the lost download: full-2026-12-31 (/backup/2d131a3c.tar on the Pi, 6874603520 B, 263 chunks; made 14:50 CET by ha backups new; the newer 'Automatic backup 2026.12.4' was encrypted and lacked media/share/addons/local). Pi's sha256 in /home/vscode/gerd-backup/pi.sha256. fetch.sh rewritten (/home/vscode/gerd-backup-tools/fetch.sh, FILE= PAR=), running since 14:50 CET: FILE=2d131a3c.tar PAR=1, setsid, log /home/vscode/gerd-backup/fetch.log. Resume after a crash: sudo ~/.claude/sungrow/vpn.sh up gerd, rerun the same. Done: cat chunks/[0-9]* > full-2026-12-31.tar, sha256sum against pi.sha256, then AC #1, then vpn.sh down. Uncommitted: this task.

2026-12-31 15:00 CET (save): running, 1/263 chunks (about 6.8 min each, ETA 2027-01-01 about 21:00 CET). FILE=2d131a3c.tar PAR=1 fetch.sh, log /home/vscode/gerd-backup/fetch.log; tunnel sg-gerd up. Session cron job at :23 reports hourly, restarts the fetch if it died, and at 263 joins and compares with pi.sha256; AC #1 (delete the two tmp snapshots) only after the maintainer's go. Resume after a crash: as in the 14:53 note. Uncommitted: this task.

2026-12-31 15:48 CET (save): running, 7/263 chunks, about 7 min each, ETA 2027-01-01 about 21:00 CET. Chunk 6 failed once at 15:34 (ssh: message authentication code incorrect, i.e. corrupted in transit) and was retried. Resume and uncommitted as in the 15:00 note.

2026-12-31 16:48 CET (save): running, 15/263 chunks, about 7.3 min each; ETA now 2027-01-02 about 00:00 CET. One failed try so far (chunk 6). Resume and uncommitted as in the 15:00 note.

2026-12-31 17:48 CET (save): running, 24/263 chunks, about 7.5 min each; ETA now 2027-01-02 about 05:30 CET. Resume and uncommitted as in the 15:00 note.

2026-12-31 18:18 CET (save): fetch.sh running, 28/263 chunks. Resume as in the 15:00 note. Uncommitted: this note.

2026-12-31 18:48 CET (save): running, 32/263 chunks, about 7.6 min each; ETA now 2027-01-02 about 12:00 CET. Resume as in the 15:00 note. Uncommitted: these notes.

2026-12-31 21:48 CET (save): running, 55/263 chunks, about 7.5 min each. ETA corrected: 2027-01-01 about 23:30 CET (the 16:48 and 17:48 notes' ETAs of 2027-01-02 were miscomputed). Resume as in the 15:00 note. Uncommitted: these notes.

2026-12-31 22:20 CET: paused on the maintainer's go by the GitHub activity check session for a read-only diagnosis at bar12 (T-360 (Read framing section)): fetch.sh's parent SIGSTOPped, tunnel switched to bar12 for 10-20 min, then back to gerd and SIGCONT. The hourly job neither restarts fetch.sh nor runs vpn.sh until that session says resumed.

2026-12-31 22:34 CET: resumed. The other session's bar12 diagnosis is done, the tunnel is back on sg-gerd, fetch.sh (pid 46136) continues with chunk 61 since 22:34 CET; chunk 60 finished at 22:23 before the switch. The hourly job runs as before.

2026-12-31 22:48 CET (save): running after the bar12 pause, 63/263 chunks, about 6.5 min each, ETA 2027-01-01 about 20:30 CET. Resume as in the 15:00 note. Uncommitted: the notes since 18:18.

2026-12-31 23:48 CET (save): running, 69/263 chunks. Chunk 69 failed once at 23:29 (Pi not responding) and its retry ran at about 10 KB/s instead of 60. Resume as in the 15:00 note. Uncommitted: the notes since 18:18.

2027-01-01 01:48 CET (save): running, 74/263 chunks, but slow since about 00:10 CET: chunks 71 and 72 took 27 and 36 min (before: 6-7), about 12 KB/s; no failures since chunk 69's retry. The GitHub activity check session reads gerd's inverter through the Pi's proxy for about 5 min from 01:50 CET (T-360 (Read framing section)), not touching the tunnel or fetch.sh. Resume as in the 15:00 note. Uncommitted: the notes since 18:18.

2027-01-01 02:16 CET: PAUSED on the maintainer's go, for about 15 min, so the GitHub activity check session can read gerd's inverter (T-360 (Read framing section)). The Pi took 6-8 s to accept connections; it was idle (load 0.24), so the router-to-Pi link, full with the download, is the likely cause. fetch.sh killed (parent, the chunk's child and its ssh), 77/263 kept, 0077.tmp removed. The hourly job must not restart it until the maintainer says resume. Resume: cd /home/vscode/gerd-backup && FILE=2d131a3c.tar PAR=1 setsid nohup /home/vscode/gerd-backup-tools/fetch.sh >>fetch.log 2>&1 </dev/null &. Tunnel sg-gerd stays up.

2027-01-01 02:21 CET (save): still paused, 77/263. The GitHub activity check session reads gerd until about 02:35 CET, then takes sg-gerd down for a few minutes to read the maintainer's inverter and brings it back; the maintainer asked it to send 'resume'. Start nothing on the tunnel before that. Wiki: gerd-link-saturation-2027-01-01 (raw note, source page, installation gerd, index, log), uncommitted with these notes.

2027-01-01 02:22 CET: resumed on the other session's 'resume' (its reading done, sg-gerd back up): PAR=1 fetch.sh restarted, from chunk 77. The hourly job runs as before.

2027-01-01 03:48 CET (save): running, 85/263 chunks; since about 03:00 CET back up to about 5.3 min a chunk (about 80 KB/s), ETA 2027-01-01 about 19:30 CET. Resume as in the 15:00 note. Uncommitted: this note.

2027-01-01 06:19 CET (save): running, 100/263 chunks, about 6 min each since 05:00, ETA 2027-01-01 about 22:30 CET. Resume as in the 15:00 note.

2027-01-01 07:48 CET (save): running, 106/263 chunks, slow again since about 07:00 CET (14-17 min a chunk); ETA 2027-01-02 about 15:30 CET at 12 min. Chunk 103 took two tries. Resume as in the 15:00 note. Uncommitted: this note.

2027-01-01 08:48 CET (save): running, 109/263 chunks, about 20 min a chunk this morning; ETA 2027-01-02 about 23:00 CET at 15 min. Chunk 108 failed once at 08:39 (ssh: message authentication code incorrect), retried. Resume as in the 15:00 note. Uncommitted: the notes since 07:48.

2027-01-01 10:48 CET: 119/263 chunks at 10:41, about 9.5 min per chunk, all first try; ETA about 2027-01-02 09:30 CET. fetch.sh (PAR=1) running, log /home/vscode/gerd-backup/fetch.log; resume if stopped: cd /home/vscode/gerd-backup && FILE=2d131a3c.tar PAR=1 setsid nohup /home/vscode/gerd-backup-tools/fetch.sh >>fetch.log 2>&1 </dev/null &. At 263: join chunks/[0-9][0-9][0-9][0-9] into full-2026-12-31.tar, compare sha256 with pi.sha256; the maintainer then decides AC #1 and the tunnel. Nothing uncommitted from this session.

2027-01-01 13:48 CET: 134/263 at 13:41 (chunk 134 on its second try after an ssh timeout at 13:17), about 12 min per chunk since 10:41; ETA about 2027-01-02 15:30 CET. fetch.sh running; resume and join steps as in the earlier notes. The rest of the session's work went to the GitHub activity check session; this session watches only the download.

2027-01-01 16:48 CET: 147/263 at 16:41; the pace fell from about 12 to about 19 min per chunk since 15:45 (gerd's line busier in the evening, all first try); ETA between 2027-01-02 21:00 and 2027-01-03 05:00 CET. Brief outages at 13:17, 14:13-14:31 and 15:15 were retried by fetch.sh. fetch.sh running.
<!-- SECTION:NOTES:END -->
