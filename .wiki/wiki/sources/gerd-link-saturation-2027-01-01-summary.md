---
type: source
title: gerd-link-saturation-2027-01-01.md
source_path: raw/gerd-link-saturation-2027-01-01.md
ingested: '2027-01-01'
created: '2027-01-01'
tags: [gerd, contention]
---

# A backup download fills the link to gerd's Pi

Raw note: `.wiki/raw/gerd-link-saturation-2027-01-01.md`; the link measured before it:
`.wiki/raw/gerd-remote-throughput-2026-12-30.md`.

- One SSH stream downloading a backup from the Home Assistant Pi ran at about 60 KB/s, and from about
  00:10 CET at about 12 KB/s, with connection timeouts in between.
- Meanwhile the Pi took 6-8 s to accept a connection on ports 22 and 8123 while the router behind the same
  tunnel answered in 0.02 s, and a Modbus reading through the Pi's modbus-proxy add-on slowed with it.
- The Pi was idle (load 0.24, CPU 95 % idle, no I/O wait). The bottleneck is the router-to-Pi hop, which
  one bulk stream fills; a reading through the proxy waits behind it, so a download is paused before a
  reading there. Pages: [installation gerd](../entities/installation-gerd.md),
  [contention](../concepts/contention.md).
