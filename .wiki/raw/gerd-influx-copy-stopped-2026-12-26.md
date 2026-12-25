# gerd's InfluxDB copy, stopped after a second kill, 2026-12-26

Raw note, follows `gerd-influx-copy-2026-12-26.md`. Times are CET.

- 00:47 the copy resumed on the host with the window-by-window script (`V1.copy_all`), `--chunk-days 7 --pause 30`.
  Before it wrote a window, **00:48:19 InfluxDB exited by signal 9 again** and restarted a second later; the copy
  stopped on a broken answer (`IncompleteRead`). Its start-up asks each of the 189 series for its first point
  (`prepare`, a `FIRST()` over the whole history), one after the other; that alone was enough.
- The host had no headroom before it started: at 00:47 swap was full (0 MB free of 1250), InfluxDB at 2.5 GB.
  Per add-on afterwards: InfluxDB 1.9 GB, Home Assistant 0.33 GB, Studio Code Server 0.16 GB, MariaDB 0.12 GB, the rest
  small. InfluxDB's resting size comes from 152 shards on the in-memory index (its log, *Mixed shard index types*).
- Home Assistant's log: *Resumed, lost 40 events* (00:37) and *Resumed, lost 72 events* (00:48).
- Stopped there. Copied so far: `total_pv_generation` and the first pair of the unpaced run on the host (`ok` each),
  part of `battery_charging_power` and of the pairs the unpaced run reached; every copy is resumable from the plan file
  in `/share/influx-copy`.
