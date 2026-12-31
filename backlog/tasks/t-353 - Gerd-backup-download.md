---
id: T-353
title: Gerd backup download
status: Ready
assignee: []
created_date: '2026-12-30T22:32:45Z'
updated_date: '2026-12-31T16:48:44Z'
field_updated_at:
  content: '2026-12-31T16:48:44.451Z'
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
<!-- SECTION:NOTES:END -->
