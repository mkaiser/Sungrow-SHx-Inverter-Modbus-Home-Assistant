# gerd: the paced InfluxDB copy, and the host going down (2026-12-26)

Notes from the session, CET. Follows `gerd-influx-copy-stopped-2026-12-26.md`.

- 01:02 the copy resumed on gerd's host (`influx_copy.py --chunk-days 7
  --pause 30 --since 2023-11-01 --max-heap-mb 700 --write`), window by window
  over all 189 series.
- 01:05 to 02:30, sampled every 2 minutes from the dev container: windows
  2023-11-09 to 2024-07-25 written, about 1 to 1.5 minutes each; the busiest
  week about 1.06 million points. The InfluxDB add-on's container memory
  swung between 0.97 and 1.91 GB; swap free on the host stayed at 205 to
  244 MB. No new OOM kill of InfluxDB in that time. The heap guard waited
  36 times by 02:30.
- 02:33 the tunnel's handshake stopped (last handshake about 58 minutes old
  at 03:37); the watcher lost the host. Restarting the tunnel at 03:38 brought
  SSH back.
- 03:39 the copy was still running: last window written 2025-03-06 ..
  2025-03-13 (574,570 points), then "waiting: the server holds 701 MB"; 69
  waits in all, no MISMATCH, no Traceback. `ha apps stats` no longer
  returned within 2 minutes.
- 03:41 to 03:45 SSH timed out in the banner exchange while port 8123 still
  answered in 0.1 s; the Supervisor API call for the add-on's stats did not
  return.
- 03:45 "No route to host"; from 03:47 port 8123 and port 22 gave no answer
  while gerd's router answered. Still down at 03:58.

The host is a Raspberry Pi with 4 GB, the maintainer says (`free -m`
shows 3.8 GB).

What it shows: on a 3.8 GB host whose swap is nearly full, the heap guard
(InfluxDB's heap under 700 MB before each window) kept InfluxDB itself from
being killed, but not the host from running out: the whole machine stopped
answering after about 2.7 hours of paced writing into old shards. The guard
measures InfluxDB's heap, not the host's free memory.
