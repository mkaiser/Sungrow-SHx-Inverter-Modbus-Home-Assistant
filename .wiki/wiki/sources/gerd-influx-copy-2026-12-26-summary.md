---
type: source
title: gerd-influx-copy-2026-12-26.md
source_path: raw/gerd-influx-copy-2026-12-26.md
ingested: '2026-12-26'
created: '2026-12-26'
tags: [gerd, influxdb, legacy-ids, memory]
---

# gerd's InfluxDB copy, 2026-12-25/26

Raw notes: `.wiki/raw/gerd-influx-copy-2026-12-26.md`, `.wiki/raw/gerd-influx-copy-stopped-2026-12-26.md`.

- [gerd](../entities/installation-gerd.md)'s InfluxDB 1.13.2 add-on on a 4 GB host, 152 shards on the in-memory
  index: 189 series, 146.5 million points to copy to the device-scoped ids; the pairs came mostly from outside the
  diagnostics download, his switch predating it ([adopting the legacy entity ids](../concepts/legacy-id-adoption.md)).
- Over a VPN: about 480 points per second. On the host: some 300 times faster.
- **Killed for memory twice**: pair after pair after eight minutes; window by window before the first window, from the
  first-point query of every series in a row, with swap already full. Home Assistant lost 40 and 72 events. Stopped
  with a few pairs copied; resumable.
