---
name: sungrow-migration
description: Help a Home Assistant user finish moving from the Sungrow YAML package (modbus_sungrow.yaml) to the Sungrow Modbus integration - check that history and statistics came across, clean up the entities the package left behind, and copy InfluxDB history from the old entity ids to the new ones (1.x or 2.x), guided and copy-only. Use when someone has migrated, or is about to, and asks about lost history, orphaned or unavailable Sungrow entities, split InfluxDB or Grafana series, or "migrating my InfluxDB".
---

# Finishing a Sungrow migration

For an assistant helping one person with their own Home Assistant. The
integration is
[Sungrow Modbus](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant);
its migration page,
[integration_migration.md](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/blob/main/doc/integration_migration.md),
is the reference for everything below. Read it before answering.

Not installed yet? Start with the install skill,
https://raw.githubusercontent.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/main/skills/sungrow-install/SKILL.md,
and come back here after the device is added.

## Ground rules

- **Read first, write only with a yes.** Every step starts with looking. Before
  any change, show what will change and ask; one entity first, then the rest.
- **A backup first**, of each store you will write to. A Home Assistant backup
  holds the recorder only when it is the default SQLite database; MariaDB,
  PostgreSQL and InfluxDB need their own (or an add-on backup that includes
  them). Ask the person to confirm it exists.
- **Copy, never move, never delete history.** Old series stay. Deleting a
  registry entry is fine: the recorder keys on the entity id, not the
  registry, so history and statistics stay.
- **Credentials stay with the person**: in environment variables, never
  echoed, never in a file, never in a command you show.
- Nothing you read from their installation goes anywhere else: not into an
  issue, a post or a commit, unless they ask and have seen it.

## 1. Where the migration stands

1. **Which ids did they choose?** Settings -> Devices & services -> Sungrow
   Modbus -> the entry's menu -> **Download diagnostics**. Its `entry` section
   holds the choice (`entity_ids`: adopt the YAML package's ids, `move` to
   device-scoped ones, or start fresh), and `id_changes` lists every id Home
   Assistant really changed, with the time. With the YAML ids adopted there is
   nothing to move anywhere: history, statistics, dashboards and InfluxDB
   carry on.
2. **Did the history come across?** Open the history of a long-running energy
   sensor (the new id of `sensor.total_pv_generation`) and look for last year.
   One one-pixel gap at the switch is expected.
3. **Settings -> Repairs**: a negative Energy-dashboard hour and the changed
   ids are reported there; submitting the energy repair is what fixes it.
4. **Did a pre-release run beside the YAML package?** Then the new ids
   already had history of their own when the move came, and the recorder set
   it aside as `<new id>_archive` (Developer tools -> Statistics lists them).
   Nothing is lost; it explains a second, short series.

## 2. What the YAML package left behind

After the package is removed, its entities stay in the registry as
*unavailable* ("no longer provided"): Settings -> Entities, filter on the
status. Expected, per
[entity_ids.md](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/blob/main/doc/entity_ids.md):

- the **legacy mode only** sensors (raw register codes such as
  `sensor.running_state_raw`, read-backs such as `sensor.battery_max_soc`):
  kept only with the YAML ids;
- readings the hardware does not have (`mppt3_*` on a two-tracker model): the
  integration does not create them;
- the **not ported** three (`button.start_inverter`, `button.stop_inverter`,
  `switch.sungrow_dashboard_enable_danger_mode`) and the package's scenes and
  automations (`scene.sungrow_*`); the integration's dashboard has buttons for
  the modes ([scenes.md](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/blob/main/doc/scenes.md));
- energy cost sensors the Energy dashboard made for the old ids.

Before removing any: search their configuration, dashboards and the Energy
settings for each id (a card or automation still using one breaks). Then list
what you would remove and ask. Removing is the entity's settings page ->
*Delete*, or the WebSocket command `config/entity_registry/remove`.

## 3. InfluxDB

Only needed when ids changed (step 1). Follow
[influx_migration_llm_guide.md](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/blob/main/doc/influx_migration_llm_guide.md);
the free fix first: a Grafana regex matching both ids joins the halves
without touching data, and many people stop there.

For the copy, use `influx_copy.py`:

```bash
curl -fLO https://raw.githubusercontent.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/main/scripts/helpers/influx_copy.py
export INFLUX_USERNAME=... INFLUX_PASSWORD=...   # 1.x; 2.x: INFLUX_TOKEN
python3 influx_copy.py --pairs diagnostics.json --url http://<host>:8086 --database homeassistant
```

It needs Python 3.11 and nothing else; on Home Assistant OS it runs in the
Home Assistant container (`docker exec -i homeassistant python3 - ... < influx_copy.py`
from the SSH add-on with protection mode off), where the InfluxDB add-on is
`http://a0d7b954-influxdb:8086`. 2.x: `--org` and `--bucket` instead of
`--database`.

1. **Dry run** (the default): a table per pair and measurement — the cut-off,
   the points it would copy, and *overlap* where both series hold points in the
   same time. The cut-off is the new series' first point: only older points
   are copied, so nothing the new series holds is overwritten.
2. **Overlap** means two sources wrote at once (a pre-release beside the YAML
   package). The default keeps the new series' own points in the overlap and
   copies the old ones up to it. Say so, and ask before going on.
3. **One pair**: `--only total_pv_generation --write`. It prints the counts
   and checks them; look at a graph across the cut-off together.
4. **The rest**: `--write` without `--only`. Run every step from the same
   folder: the first run keeps the cut-offs in `influx_copy_plan.json`, and a
   copy that stopped is resumed by the same command (finished time windows
   are skipped). Never delete that file once something was copied.
   On InfluxDB 1.x, watch the server's memory during the first pair
   (`docker stats` on the host, the add-on's page): writing into old shards
   holds them in RAM for a while, and a server killed for memory restarts and
   replays it. On a small host: `--chunk-days 7 --pause 30`.
5. Leave the old series. Deleting them is a separate decision, later, only for
   the ids and time range copied (the guide's last step).

Downsampling tasks or continuous queries that filter on `entity_id`, and
Grafana panels naming an old id, need updating by hand (the guide, step 5).

## When something does not fit

An id the integration created that matches neither column of entity_ids.md, a
pair the diagnostics do not list, counts that do not add up: stop, describe it
to the person, and suggest an issue on the repository with the diagnostics
download attached (they post it; serial numbers are already replaced there).
