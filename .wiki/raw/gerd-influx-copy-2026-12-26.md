# gerd's InfluxDB: copying the YAML package's series to the device-scoped ids, 2026-12-25/26

Raw note. The maintainer asked for it, following `skills/sungrow-influx-migration`. Over gerd's WireGuard tunnel, the
host proven by its SSH key before any credential went out. Times are CET. Nothing read from the database goes into the
repository; counts only.

## The server

- The InfluxDB add-on (`a0d7b954_influxdb` 6.0.1, InfluxDB 1.13.2), database `homeassistant`, retention `autogen`
  without an end, no continuous queries. Its log says *Mixed shard index types*: 152 shards on the in-memory index, 14
  on TSI. The host: 3.8 GB of memory, swap 1.25 GB, 189 GB free disk.
- A backup of the add-on first (`pre-influx-copy-2026-12-25`, 3.9 GB), 23:14-23:19.

## The pairs

- The diagnostics download listed 40 id changes, all `fresh_beside_yaml`, stamped with the restart of the evening's
  update: gerd's options switch to device-scoped ids (2026-11-25) predates the list. The rest came from the entity
  descriptions (YAML id beside device-scoped id, kept to the new ids in gerd's registry) and the `_2` ids an older
  package version left: 165 candidate pairs.
- Dry run, 23:26-23:35 over the tunnel: 189 series (a binary sensor's points sit in two measurements, `state` and its
  own), 146,464,987 points to copy, no overlap, every cut-off 2026-11-24 or 2026-11-25, 63 series into another
  measurement than the old one.

## The copy

- Over the tunnel: `total_pv_generation` (59,934 points) in about 2 minutes, `ok`. `battery_charging_power` reached
  868,956 of 1,117,239 points in about 30 minutes: about 480 points per second, some 85 hours for the rest. InfluxDB's
  memory 1.88 -> 2.18 GB.
- On the host instead: the SSH add-on has no `docker` (protection mode on) and no Python; `apk add python3` gave
  Python 3.14.11 (gone at the add-on's restart). The script, the pair file and the plan in `/share/influx-copy`; the
  add-on reaches InfluxDB at `a0d7b954-influxdb:8086`.
- A launch that read the credentials inside the backgrounded job started nothing: a background job's `read` gets an
  empty input. Read in the foreground, only Python in the background, it ran from 00:29.
- **Unpaced, pair after pair, 7-day windows**: about 320 windows of some 57,000 points in the first 75 s, one pair `ok`;
  InfluxDB's memory 1.09 -> 1.83 -> 2.30 -> 2.62 GB at 00:31-00:37. **00:37:58 InfluxDB exited by signal 9** and
  restarted a second later; the copy's connection dropped (`RemoteDisconnected`). Home Assistant's log: *Cannot connect
  to InfluxDB* and *Resumed, lost 40 events*. At 00:42 InfluxDB at 2.05 GB, swap 1149 of 1250 MB used.
