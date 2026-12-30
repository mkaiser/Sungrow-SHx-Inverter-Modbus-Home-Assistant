# Moving InfluxDB series to new entity ids: a guide for an AI assistant

This page is written for an AI assistant (Claude, ChatGPT, a local model)
that a user has asked to carry their InfluxDB data across an entity id
change. A user can hand it over as is: *"Read this guide and help me move my
InfluxDB data."* It is also a checklist a person can follow by hand.

The integration does not do this itself, on purpose. It cannot reach the
user's InfluxDB, and should not be able to. The work depends on details only
the user's own installation has: InfluxDB 1.x or 2.x, the measurement
settings, retention policies, downsampling tasks. A write that goes wrong
mixes up the user's history and cannot be undone. A guided session, in which
every write is shown first and confirmed, is the safer tool.

The guided way with the copy script is a skill an assistant can fetch and
follow: [sungrow-influx-migration](https://raw.githubusercontent.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/main/skills/sungrow-influx-migration/SKILL.md).
This page holds the background and the manual routes.

## Ground rules

1. **Find out first whether anything needs moving.** A user who kept the YAML
   package's entity ids ([integration_migration.md](integration_migration.md))
   writes to the same series as before: nothing needs doing. Only *Move to new
   IDs* (the answer setup fills in), *Start fresh* or renamed entities split
   series.
2. **Offer the free fix first.** A Grafana regex that matches both ids, for
   example `/^(total_dc_power|sh10rt_total_pv_input_power)$/`, joins the two
   halves in every panel without touching data. Many users stop there.
3. **Read before writing.** Every step before the copy is a read-only query.
4. **A backup comes first**: `influx backup` (2.x) or
   `influxd backup -portable` (1.x). Ask the user to confirm it exists.
5. **Copy, never move.** Write the old points under the new id and leave the
   old series in place. Never delete anything unless the user asks for it
   later, separately, after looking at their dashboards.
6. **Show every write before running it, and get a yes for each batch.**
   Start with one entity, check it, then do the rest.
7. **Credentials stay with the user.** Ask them to put the token or password
   in an environment variable. Never echo it, write it to a file, or paste it
   into a query you show.

## Step 1: how the user's InfluxDB stores Home Assistant

Read the `influxdb:` section of the user's `configuration.yaml`, or the
InfluxDB integration's options in the UI, and note:

| Setting | Why it matters |
| --- | --- |
| `api_version` (1 or 2), host, `database` / `bucket` | Which query language and client to use. The defaults are `home_assistant` (1.x) and `Home Assistant` (2.x), not `homeassistant` |
| `measurement_attr`, `override_measurement`, `default_measurement` | The **measurement** a point lands in. By default it is the entity's unit (`W`, `kWh`, `%`); an entity without a unit falls back to `default_measurement`, or else to the entity id |
| `tags`, `tags_attributes` | Extra tags that are part of every series key and must be copied unchanged |
| `include` / `exclude` | Whether the new ids are recorded at all |

On every point Home Assistant writes the tags `entity_id` and `domain`. The
`entity_id` tag holds the **object id** only, without the domain:
`total_dc_power`, not `sensor.total_dc_power`. A numeric state goes in the
field `value`, a text state in `state`, and attributes become further fields.

Filter on **both tags** wherever a query below names an id. Two domains can
share an object id: the YAML package's `number.export_power_limit` and
`switch.export_power_limit` do, and move to two different new ids.

Check this against the data instead of assuming it:

```sql
-- 1.x
SHOW MEASUREMENTS
SHOW TAG VALUES FROM "W" WITH KEY = "entity_id" WHERE "entity_id" =~ /total_dc_power/
```

```flux
// 2.x
import "influxdata/influxdb/schema"
schema.tagValues(bucket: "Home Assistant", tag: "entity_id",
                 predicate: (r) => r.entity_id =~ /total_dc_power/, start: 0)
```

## Step 2: the pairs of old and new ids

Ask the user for the pairs from their own Home Assistant, which is the only
reliable source: a renamed entity has the name the user gave it, not a
generated one. Three ways to get them, the first the best:

- **The entry's diagnostics download**, where the integration changed the ids
  itself (a repair under Settings → Repairs says so): Settings → Devices &
  services → Sungrow Modbus → the entry's menu → **Download diagnostics**. Its
  `id_changes` holds each old and new id, as Home Assistant really gave them:

  ```bash
  python scripts/helpers/influx_migration.py --pairs <download>.json --format table
  ```

- **This repository's helper** prints the pair of every entity that has both
  ids (the YAML package's raw-code sensors have no new id; it names what
  replaces each), given the device's name *exactly as Home Assistant shows it*, and its area if
  it has one: Home Assistant puts the area in front, so "SH10RT" in the area
  "Garage" gives `garage_sh10rt_…`:

  ```bash
  python scripts/helpers/influx_migration.py --device "SH10RT" --area "Garage" --format table
  ```

- **The user's entity list** (Settings → Entities, filtered by the
  integration) for the ids that exist now.

Keep only the pairs where **both** ids appear in InfluxDB. For each pair,
query the old id's last point and the new id's first point. The old series
should end where the new one starts, at the migration. If they overlap, stop
and ask: two sources wrote at once, and copying would mix them up.

The usual reason is a **pre-release of the integration that ran beside the
YAML package** on device-scoped ids, before the move. The recorder handled
that case at the move: it set the pre-release's own history aside as
`<new id>_archive` and moved the package's history onto the new id. InfluxDB
was not touched, so there the new id holds the pre-release's points from its
first day. The cut-off below (the new series' first point) keeps those and
copies the package's points up to them: no point is overwritten, and the
overlap weeks show the pre-release's readings rather than the package's. Say
so before copying.

**Check the measurement too.** If an entity's unit changed, its points move
to another measurement as well as to another id. The integration keeps every
adopted entity's unit, so this applies only to a unit the user set
themselves. *Daily consumed energy (filtered)* declares no unit in the YAML
package but took `kWh` from its source, as every Home Assistant filter sensor
does, so its points are already in `kWh`. Copy a series whose unit did change
into the new measurement.

## Step 3: what to copy

For each pair, copy every point of the old series that is **older than the
new series' first point**, and every one **inside a gap of a day or more in
the new series** (where the YAML package's two ids took turns), into the new
id, the measurement it now uses, the same fields and the same other tags.
Copying only where the new series holds nothing matters: InfluxDB merges
points that share a measurement, tag set and timestamp, so an overlapping
copy would overwrite real points in the new series. Find the gaps by counting
the new series per day, a week per query, never by reading it whole.
`influx_copy.py` does this on 1.x; on 2.x it copies before the cut-off only.

Count the points to copy, per pair, and show the user the table before
writing anything:

```sql
-- 1.x
SELECT COUNT("value") FROM "W" WHERE "entity_id" = 'total_dc_power' AND time < '<first new point>'
```

```flux
// 2.x
from(bucket: "Home Assistant")
  |> range(start: 0, stop: <first new point>)
  |> filter(fn: (r) => r.entity_id == "total_dc_power")
  |> count()
```

## Step 4: the copy

**InfluxDB 2.x**: one Flux query per pair, in the Data Explorer or with
`influx query`. If `range(start: 0)` times out, split it by year or month:

```flux
from(bucket: "Home Assistant")
  |> range(start: 0, stop: <first new point>)
  |> filter(fn: (r) => r.entity_id == "total_dc_power")
  |> set(key: "entity_id", value: "sh10rt_total_pv_input_power")
  |> to(bucket: "Home Assistant")
```

The `stop:` is the point: without it the copy overwrites the new series' own
points wherever old and new overlap.

**Either version**: `scripts/helpers/influx_copy.py` does Steps 2 to 4 over
the HTTP API, standard library only. Its 2.x path was never run on a 2.x
server: read the dry run's table and check one pair before the rest. Its
pacing flags (`--pause`, `--since`, `--max-heap-mb`) are for 1.x, and it
refuses them on 2.x. Without `--write` it only reads and
prints a table per pair: the measurement (`V>A` where the unit changed and the
copy goes to the new measurement), the cut-off, the points to copy, and
*overlap*. With `--write` and `--only <object id>` it copies one pair and
checks the count; then the rest. Credentials from the environment
(`INFLUX_USERNAME`/`INFLUX_PASSWORD`, or `INFLUX_TOKEN`).

The cut-offs are decided once, at the first run, and kept in
`influx_copy_plan.json` in the working folder: run every step from the same
folder. A copy that stops (InfluxDB restarted, the connection dropped) is
resumed by the same command; it compares each time window and skips the ones
already there. Planning afresh would not do: a copied point moves the new
series' first point back, and with it the cut-off. On 1.x, writing into old
shards costs the server memory (each shard's index and write cache stay in
RAM until it is idle, 10 minutes by default). The copy therefore goes
window by window, every pair in one 7-day window (one shard) before the next;
on a host with 4 GB or less, pace it from the start with `--pause 30` and
watch its memory. A host with no memory to spare (swap nearly full) is no
place for the copy: on a Raspberry Pi with 4 GB, InfluxDB was killed for memory twice, and
Home Assistant lost the events of those seconds each time; paced with the heap
guard, InfluxDB survived and the copy finished, but the host, Home Assistant
included, answered nothing for hours until it was restarted.
Offer the Grafana regex there. On a host with room, add
`--since <date> --max-heap-mb 700`: the copy then asks no old series for its
first point (each such query reads the whole history), and waits before each
window while the server's heap is above the limit. The run without `--write`
before it is not paced: it asks every new series for its first point and
counts every old series whole. The guard watches InfluxDB, not the host: watch the
host's free memory and swap too.

```bash
python influx_copy.py --pairs <download>.json --url http://<host>:8086 --database <database>
python influx_copy.py --pairs <download>.json --url http://<host>:8086 --database <database> \
  --only total_pv_generation --write
```

**InfluxDB 1.x** by hand: InfluxQL cannot rewrite a tag value, because the tag
is part of the series key and `SELECT … INTO` keeps it. There are two routes:

- `influx_copy.py` above, which reads the old series in windows of seven days
  and writes each point back with the new `entity_id`. It works the same on
  every installation, and each window is checked.
- Export, rewrite and import, by hand: `influx_inspect export`, a `sed` per
  pair on the line protocol (anchored on `,entity_id=<old>` followed by a
  comma or a space, and on the pair's `domain`), import into a **new**
  database. Use it for very large series. It needs shell access to the InfluxDB host. The importer writes
  into the database the export file names in its `# CONTEXT-DATABASE:` line
  (and creates the one in `CREATE DATABASE`), whatever the command line
  says: change both lines to the new database's name before importing, or
  the rewritten points land in the live database.

Whichever route: one entity first, the counts compared (Step 3's count must
now also be found under the new id), a Grafana panel spanning the migration
looked at together with the user, and only then the rest.

## Step 5: what else keys on the id

- **Downsampling**: InfluxDB 2.x tasks and 1.x continuous queries that filter
  on `entity_id` write future points under the old id, or none. Show them to
  the user, and copy the downsampled buckets the same way if they hold
  history.
- **Grafana**: panels and alerts that name an old id. After a copy, the new
  id alone shows the full history, and a regex over both ids (ground rule 2)
  has to go: it counts each copied point twice in a sum, a count or an
  integral.
- **Retention**: copied points keep their timestamps, so a retention policy
  deletes them on the same schedule as the originals.

## Step 6: the old series

Leave the old series in place. It costs disk space and nothing else. If the
user later asks to delete it, do it only after they confirm that Grafana
shows the copied history, and only for the ids and time range copied.

**The bound is the copy's cut-off**, not the new series' first point read
now: after the copy the new series starts with the oldest copied point, and
`time <` that matches nothing. The cut-offs are in `influx_copy_plan.json`.
Where that file is gone, stop: the data no longer says where each copy ended.
The old id's points after the cut-off (the stretch a pre-release wrote beside
the YAML package) were never copied and must stay.

On 1.x the copy script prints the statements from its plan file, one per
pair whose copy checks out, and runs none of them:

```bash
python influx_copy.py --pairs <download>.json --url http://<host>:8086 --database <database> \
  --delete-statements
```

```sql
-- 1.x, one per pair: no FROM, so an id whose unit changed goes from every
-- measurement it lives in; the domain keeps another domain's id of that name
DELETE WHERE "entity_id" = 'total_dc_power' AND "domain" = 'sensor' AND time < '<cut-off>'
```

```bash
# 2.x (not tried on a 2.x server): no _measurement, for the same reason
influx delete --bucket "Home Assistant" --start 1970-01-01T00:00:00Z \
  --stop '<cut-off>' --predicate 'entity_id="total_dc_power" AND domain="sensor"'
```

One pair first, then the counts and a Grafana panel, then the rest. On 1.x a
delete frees no disk at once: it writes tombstones beside the shard's files,
and the space comes back when the shard is fully compacted again, once it has
had no writes for `compact-full-write-cold-duration` (4 hours by default). A
series left with no points also leaves the index, which on the in-memory
index frees RAM.

## Other stores

- **Prometheus** cannot rewrite history. Use a recording rule, or a query
  that combines both names, such as `label_replace`.
- **MQTT statestream and Node-RED** hold no history. Update the topics and
  flows that name the old ids.
