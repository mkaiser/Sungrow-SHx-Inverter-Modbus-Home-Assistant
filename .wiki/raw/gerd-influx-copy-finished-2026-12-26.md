# gerd: the paced InfluxDB copy finished while the host was unreachable (2026-12-26)

Notes from the session, CET. Follows `gerd-influx-copy-host-down-2026-12-26.md`.

- 11:44 gerd's host answered again (tunnel up, SSH key proven); its uptime
  was one minute, so it had been restarted on site. Swap 0 used of 1250 MB,
  InfluxDB add-on 6.0.1 started at 0.82 GB, Home Assistant 2026.11.3 RUNNING
  a minute later; both Sungrow entries and the InfluxDB entry loaded.
- `/share/influx-copy/copy.log` was last written at 07:08: the copy had run
  to its end, through the last window 2026-11-19 .. 2026-11-26, while the host
  answered nothing on the network from about 03:45. Its check: 158 groups
  `ok`, as many as the dry run planned pairs, no MISMATCH, no Traceback; the
  heap guard waited 167 times in all.
- The InfluxDB add-on's log since the restart shows no error but the
  "failed to connect ... retrying" lines of 00:48, from the second kill.
  Home Assistant's log names an unfinished recorder session of 2026-12-25
  20:44 UTC and the wallbox repair still open.

What it shows: on that 4 GB Raspberry Pi the host did not crash outright; it
ran so short of memory that the network, SSH and Home Assistant stopped
answering for hours, while the copy and InfluxDB went on and finished. Home
Assistant's own data for those hours (recorder, InfluxDB) is still to be
looked at.
