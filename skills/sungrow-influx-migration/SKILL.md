---
name: sungrow-influx-migration
description: Copy a Home Assistant user's InfluxDB history (1.x or 2.x) from the Sungrow YAML package's entity ids to the ids of the Sungrow Modbus integration (mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant), so Grafana and InfluxDB show one series per sensor again - guided, read-only until a yes, copy only, resumable, with the server's memory and disk watched. Use when someone moved to the integration with new entity ids and asks about split InfluxDB or Grafana series, missing history in Grafana, or migrating their InfluxDB.
---

# Copying InfluxDB history to the integration's ids

For an assistant helping one person with their own InfluxDB. The background
and the manual routes are in
[influx_migration_llm_guide.md](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/blob/main/doc/influx_migration_llm_guide.md);
this page is the guided way with the copy script,
[influx_copy.py](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/blob/main/scripts/helpers/influx_copy.py).
The rest of a migration (history, leftover entities) is the migration skill:
https://raw.githubusercontent.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/main/skills/sungrow-migration/SKILL.md

## Ground rules

- **Read first, write only with a yes**: the script reads until `--write`.
  Show the table, say what will be written, ask. One pair first, then the rest.
- **A backup of InfluxDB first** (`influxd backup -portable` on 1.x,
  `influx backup` on 2.x, or a Home Assistant backup that includes the
  InfluxDB add-on). Ask the person to confirm it exists.
- **Copy, never move, never delete.** The old series stay.
- **Credentials stay with the person**: environment variables, never echoed,
  never in a file, never in a command you show.
- **The server is live**: Home Assistant writes to it all the time. Watch its
  memory and disk while copying (step 5), and stop when either runs short.

## 1. Is there anything to copy?

- **Which ids did they choose?** The entry's **Download diagnostics**
  (Settings -> Devices & services -> Sungrow Modbus -> the entry's menu):
  `entry.entity_ids` and `id_changes`. With the YAML package's ids adopted,
  InfluxDB carries on as it was: nothing to do.
- **Is that list complete?** The integration records id changes from
  0.1.72 on. Ids that changed earlier (an options switch on a pre-release,
  an id renamed by hand in the registry) are not in it, and the first start
  of 0.1.72 or later lists only the old ids whose recorder history still
  sits under them, stamped with that start's time. If they switched before,
  or the list is shorter than the ids they see split in Grafana, derive the
  rest from
  [entity_ids.md](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/blob/main/doc/entity_ids.md):
  each new id beside the YAML id it replaces, shown for `SH10RT`. Write a
  `listed.txt` of `old -> new` lines (`sensor.total_dc_power ->
  sensor.<device>_total_pv_input_power`), with their device's prefix in
  place of `sh10rt_`, and keep only the lines whose new id exists in their
  Home Assistant (Settings -> Entities, or `config/entity_registry/list`).
  An older package version can have left an id with `_2`
  (`sensor.meter_active_power_2`): add a line for it too. Then pass both,
  the older first: `--pairs listed.txt --pairs diagnostics.json`. A line
  with nothing in InfluxDB does not show in the table.
- **Do they use InfluxDB?** The InfluxDB integration (Settings -> Devices &
  services, or `influxdb:` in `configuration.yaml`): version (1.x or 2.x),
  host, database or bucket, and whether `include`/`exclude` records the new
  ids at all (binary sensors are often left out).
- **The free fix**: a Grafana regex matching both ids,
  `/^(total_dc_power|sh10rt_total_pv_input_power)$/`, joins the two halves in
  every panel without touching data. Offer it; many people stop there.

## 2. Where to run the script

It needs Python 3.11 or later and nothing else (`curl -fLO` the raw file).
It runs anywhere that reaches InfluxDB's HTTP port. Keep the diagnostics
download and the script in one folder and run **every step from that
folder**: the first run writes the cut-offs to `influx_copy_plan.json` there.

- **Home Assistant OS with the InfluxDB add-on**: the add-on is
  `http://a0d7b954-influxdb:8086`. From an SSH add-on with Python, run it
  there; otherwise inside the Home Assistant container, with the files in
  `/config`: `docker exec -e INFLUX_USERNAME -e INFLUX_PASSWORD -w /config
  homeassistant python3 influx_copy.py ...` (needs protection mode off).
- **Elsewhere**: any machine with Python and network access to InfluxDB.

Credentials: `INFLUX_USERNAME` and `INFLUX_PASSWORD` (1.x) or `INFLUX_TOKEN`
(2.x), set by the person in their shell, the value in single quotes
(`read -rs INFLUX_PASSWORD; export INFLUX_PASSWORD` keeps it off the screen):
a password with `&`, `$` or `;`, unquoted, is cut by the shell and the rest
run or printed.

## 3. The dry run

```bash
python3 influx_copy.py --pairs diagnostics.json --url http://<host>:8086 --database <db>
# 2.x: --org <org> --bucket "<bucket>" instead of --database
```

**On InfluxDB 2.x, say so first**: the script's 2.x path was never run on a
2.x server. The dry run reads only; read its table with the person, and
check the first pair in Grafana or the Data Explorer before any other. The
pacing flags below (`--pause`, `--since`, `--max-heap-mb`) are for 1.x; the
script refuses them on 2.x, where the server copies a pair's whole range in
one query.

This run is not paced, whatever flags it gets: it asks every new series for
its first point and counts every old series whole. On a small host look at
the headroom first (step 5).

A table per pair and measurement: the cut-off, the points to copy, and
*overlap*. Explain it:

- **The cut-off** is the new series' first point (or the id change, where the
  new series has no points). Older points are copied, and on 1.x also those
  inside each gap of a day or more in the new series, where the two ids took
  turns (the note says *gap(s) in the new series*). Nothing the new series
  holds is overwritten.
- **Overlap**: both series hold points in the same stretch, because two
  sources wrote at once (a pre-release beside the YAML package). The new
  series keeps its own points there. Say so, and ask before going on.
- **`V>A`** in the measurement column: the unit changed (old package versions
  filed some sensors under a wrong unit); the copy goes to the new
  measurement.
- **Disk**: on 1.x the copy took about 20-25 bytes per point on disk until
  InfluxDB compacted it (hours later, smaller). Multiply the total, compare
  with the free space of the disk InfluxDB is on, and leave a margin; the
  person decides whether to free space first.

## 4. One pair

```bash
python3 influx_copy.py ... --only total_pv_generation --write
```

It writes window by window and checks the count. Look at the new id's graph
across the cut-off together (Grafana, or Home Assistant's history if it reads
InfluxDB): the history before the switch is there, the seam is continuous.

## 5. The rest, with the server watched

```bash
python3 influx_copy.py ... --write
```

On InfluxDB 1.x, writing into old shards (years back) keeps each one's write
cache in memory until the shard has been idle for 10 minutes. A fast copy over
years can grow the server by gigabytes, and the kernel kills it for memory;
it restarts and replays those writes, and Home Assistant's writes fail for
those seconds. So:

- **Watch the memory the whole time it runs**, to stop it before the kernel
  kills InfluxDB or the host stops answering. Every few minutes: the host's
  `free -m` (available memory and free swap) and InfluxDB's own use
  (`ha apps stats a0d7b954_influxdb` from the SSH add-on, which has no
  `docker` while its protection mode is on; `docker stats` on the host; the
  add-on's page; or InfluxDB's `/debug/vars`: `memstats.HeapInuse` and the
  `tsm1_cache` entries' `memBytes`). Log each reading, with the time, beside
  the copy's log. Stop the copy (kill the Python process; it resumes where
  it was) as soon as free swap falls below half of the swap or available
  memory below about 300 MB, and wait until both are back before running the
  same command with a longer pause. Watch from outside the host as well
  (from the agent's side): a host that runs short answers nothing, the
  watcher included. Watch the disk too.
- **Look at the headroom before you start**: free memory and swap on the
  host (`free -m` from the SSH add-on), and InfluxDB's own use. A host whose
  swap is nearly full has none: stop there, tell the person, and offer the
  Grafana regex from step 1 instead. On a Raspberry Pi with 4 GB (InfluxDB at 2 GB,
  most old shards on the in-memory index, its log says *Mixed shard index
  types*) InfluxDB was killed for memory twice: unpaced after eight
  minutes, and once more right at the start, when the script asked every
  series for its first point in a row. Each time Home Assistant lost the
  events of those seconds ("Resumed, lost 72 events" in its log). Paced
  with the heap guard below, its InfluxDB was not killed again, but after
  about three hours the host ran so short that it answered nothing (not
  Home Assistant, not SSH) until someone restarted it on site, while the
  copy went on and finished: the guard watches InfluxDB, not the host.
- **Pace it** on a small host (1.x only): `--pause 30 --since <a date before the
  oldest point> --max-heap-mb 700`. The copy goes window by window, every
  pair in a 7-day window (one shard) before the next; the pause lets the
  shards it left go cold; `--since` spares the server a first-point query
  per old series while copying (each reads the whole history; in a row they
  got that host's InfluxDB killed); `--max-heap-mb` waits before a window while InfluxDB's
  heap and write caches (`/debug/vars`, no credentials needed) are above it.
  Its resting heap is a few hundred MB; leave room to the host's free memory.
  It guards InfluxDB only: the host's free memory and swap stay yours to
  watch (above).
  Memory climbing anyway: stop (Ctrl-C), wait until it falls back, run the
  same command with a longer pause.
- **Run it beside InfluxDB** where you can (the SSH add-on, with
  `apk add python3` if it has none; gone again at the add-on's restart):
  over a VPN the same copy ran some 300 times slower. Read the credentials
  into the environment in the foreground, then start only Python in the
  background (`(setsid nohup python3 influx_copy.py ... > copy.log 2>&1 &)`):
  a backgrounded `read` gets nothing.
- **Stopped or killed?** Run the same command again, from the same folder. It
  reads the cut-offs from `influx_copy_plan.json`, compares each time window
  old against new, and skips the ones already there. Never delete that file
  once something was copied: planning afresh would take the copied points
  for the new series' start and find nothing left to copy.
- Avoid queries over the whole history (`COUNT(*)` across all measurements)
  while the server is loaded: one can be enough to tip it over.

At the end every pair reports `ok`; a `MISMATCH` is a pair to look at, not to
copy again blindly.

## 6. Afterwards

- **Grafana**: panels, alerts and variables that name an old id now use the
  new one alone, and the regex from step 1 has to go: both ids now hold the
  copied points, so a panel over both counts each one twice (a sum, a count,
  an integral; a mean hides it).
- **Downsampling**: 1.x continuous queries and 2.x tasks that filter on
  `entity_id` need the new ids (the guide, step 5).
- **The old series** cost disk space and nothing else. Dropping them is a
  separate decision, later, after the person has looked at their dashboards,
  and only for the ids and time range copied (the guide, step 6). On 1.x,
  `influx_copy.py ... --delete-statements` prints the statements from the
  plan file, bounded at each cut-off (the points copied into gaps stay in the
  old series), for the pairs whose copy checks out;
  show them, and run one pair first. The space comes back hours later, at the
  shard's next full compaction. Without the plan file there is no safe bound:
  stop.

## When something does not fit

A pair the diagnostics do not list, a measurement the table did not expect,
counts that do not add up, a server that keeps restarting: stop, describe it
to the person, and suggest an issue on the repository with the dry-run table
(no credentials, no host names); they post it.
