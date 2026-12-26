---
type: source
title: gerd-influx-copy-2026-12-26.md
source_path: raw/gerd-influx-copy-2026-12-26.md
ingested: '2026-12-26'
created: '2026-12-26'
tags: [gerd, influxdb, legacy-ids, memory]
---

# gerd's InfluxDB copy, 2026-12-25/26

Raw notes: `.wiki/raw/gerd-influx-copy-2026-12-26.md`, `.wiki/raw/gerd-influx-copy-stopped-2026-12-26.md`, `.wiki/raw/gerd-influx-copy-host-down-2026-12-26.md`, `.wiki/raw/gerd-influx-copy-finished-2026-12-26.md`.

- [gerd](../entities/installation-gerd.md)'s InfluxDB 1.13.2 add-on on a 4 GB host, 152 shards on the in-memory
  index: 189 series, 146.5 million points to copy to the device-scoped ids; the pairs came mostly from outside the
  diagnostics download, his switch predating it ([adopting the legacy entity ids](../concepts/legacy-id-adoption.md)).
- Over a VPN: about 480 points per second. On the host: some 300 times faster.
- **Killed for memory twice**: pair after pair after eight minutes; window by window before the first window, from the
  first-point query of every series in a row, with swap already full. Home Assistant lost 40 and 72 events. Stopped
  with a few pairs copied; resumable.

## The paced resume, and the host going down

Resumed beside InfluxDB with `--since 2023-11-01 --max-heap-mb 700`, the copy
wrote every series' weeks from 2023-11 to 2025-03-13 in about 2.7 hours, with
no mismatch; the heap guard waited 69 times and InfluxDB was not killed again.
Then the host itself, a Raspberry Pi with 4 GB, ran out (swap had stayed at about 200 MB free):
SSH and the Supervisor stopped answering, and from about 03:45 the whole
machine was gone while the router answered
(`.wiki/raw/gerd-influx-copy-host-down-2026-12-26.md`, `.wiki/raw/gerd-influx-copy-finished-2026-12-26.md`.. The guard measures
InfluxDB's heap, not the host's free memory, so it cannot keep a host without
headroom up.

## It finished after all

The host had not crashed: the copy wrote its last window and its check at
07:08, all 158 groups `ok`, no mismatch, while the host answered nothing on
the network from about 03:45 until it was restarted on site before 11:44
(`.wiki/raw/gerd-influx-copy-finished-2026-12-26.md`). A host short of memory
can look dead from outside and still be working; it is still no place for the
copy, since Home Assistant answered nothing for those hours either.
