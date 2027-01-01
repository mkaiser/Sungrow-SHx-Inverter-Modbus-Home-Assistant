---
type: concept
title: Adopting the legacy entity ids
tags: [migration, history, entity-id, recorder]
created: '2026-10-29'
---

# Adopting the legacy entity ids

The integration replaces the YAML package, so existing users must keep their
recorder history and their dashboards. **Both are keyed by `entity_id`.** The
YAML package produces `sensor.total_dc_power`, while an entity with
`_attr_has_entity_name = True` produces `sensor.<device name>_total_dc_power`.
Get this wrong and years of history and every dashboard card break silently.

Settled and asserted in `tests/test_recorder_migration.py`. The user's guide
is `doc/integration_migration.md`, and the record of what the YAML produces is
`scripts/generate/tables/legacy_entities.py`.

- **A registry rename carries raw history and long-term statistics**, and a
  `total_increasing` sum keeps climbing across it.
- **But a rename onto an id the recorder already knows is refused**, with only
  a log line, which is exactly the YAML case. So the mechanism is to **claim
  the legacy `entity_id` at entity creation**. History then simply continues,
  with no recorder API involved. Modern ids are that, plus one rename
  afterwards.
- **Adoption needs the legacy id free** in the registry *and* in the state
  machine, or the registry silently appends `_2`.
- **Setup's filled-in answer does both in one go**: each entity is claimed on its old id before the platforms load and
  renamed to its device-scoped one once they have, when the entity has the name the id is built from. What was claimed
  is stored first, so a setup cut short is finished by the next, an entity that first appears later still brings its
  history, and an id its owner puts back stays. The YAML package's raw sensors have no device-scoped counterpart and
  stay behind (`custom_components/sungrow_modbus/id_changes.py`, `tests/test_move_with_history.py`).
- **A deleted entry's ids come back ahead of the claim.** Deleting a config
  entry keeps its entities in the registry's deleted entities, and
  `async_get_or_create` for the same unique id restores the old entity id
  rather than the `suggested_object_id` passed in. So an inverter first set up
  on device-scoped ids, deleted, and added again to migrate came back on the
  device-scoped ids (#798, Home Assistant 2026.11.2). The claim then renames
  the entry onto the legacy id when that id is free
  (`custom_components/sungrow_modbus/migration.py`, `tests/test_migration.py`).
- **A device in an area gets the area in front of a device-scoped id**
  (`sensor.<area>_<device>_<entity>`) when its ids are recreated; the switch to
  legacy ids in the options still moves those (`tests/test_entity_id_switch.py`).
- **The config flow's "Name and assign" screen renames every id of a device given an area or a name there**: Home
  Assistant 2026.12.3's frontend (20261125.7, `_flowDone` in the create-entry step) asks
  `config/entity_registry/get_automatic_entity_ids` for each entity of that device and renames it, without asking, so
  the legacy ids setup had just claimed became `sensor.<area>_<device>_<entity>` (#834, 0 of 269 left; read in the
  installed `hass_frontend` bundle). History moves with the rename. So an entity on an adopted id suggests it (next point), and the
  options page shows an entry's ids as device-scoped once its raw sensors, which exist for the legacy ids alone, are
  on automatic ones: choosing the YAML ids is then a change again (`migration.async_renamed_off_legacy_ids`).
- **An entity that sets its `entity_id` before it is added keeps that id as its automatic one**: Home Assistant 2026.12.3
  stores it as `suggested_object_id` (`homeassistant/helpers/entity_platform.py`, `_async_derive_object_ids`), and
  `async_regenerate_entity_id` answers it whatever area or device name is set; only a display name the owner gave wins.
  Setup's claim alone does not last, because adding the entity overwrites it with none. The registry's
  `object_id_base` is then empty, so the switch to device-scoped ids takes the English name itself, or a German system
  would get German ids (`migration.async_adopted_ids`, `entity.SungrowEntity.add_to_platform_start`,
  `tests/test_entity_id_switch.py`). Only on an entry that keeps the YAML ids.
- **The list of changed ids follows a later rename** by the entity's key, because the same screen renames the ids a
  move has just written down (`custom_components/sungrow_modbus/id_changes.py`, `_follow_renames`).
- **The package left split series behind at its own updates**: a new unique id or platform under the same name gave the
  newer sensor a number (`_2`) and the older years stayed under the plain id. By the package's git history (branch
  `archive/2026-legacy`) this happened between 2023 and 2025 to the consumed energies, the meter's active powers, MPPT3
  and the export limit mode. The integration takes over the living one and offers to join the rest
  (`custom_components/sungrow_modbus/split_history.py`, `tests/test_split_history.py`), found by what is recorded:
  an adopted id with a number whose plain id has statistics before the living ones begin or in a gap of them. The gaps
  are real: at one owner the two ids took turns, `_2` for three weeks and the plain id for the ten months after (#836).
- **The first hour of a statistics series shows its whole sum as growth**: Home Assistant counts "a statistic without an
  earlier row" from 0 (`homeassistant/components/recorder/statistics.py`, `_augment_result_with_change`, 2026.12.3).
  So older hours put in front of a counter's series start at a sum of 0, and the living rows are shifted to meet them,
  not the other way round.
- **An id is built once, and an update leaves it.** A release that renames an entity, a device renamed or moved
  to another area: the id keeps what it was made from. So whether the owner chose an id is not asked of the id
  Home Assistant would give today, but of every name shipped so far (`custom_components/sungrow_modbus/shipped_names.py`)
  behind any prefix the device and the areas give, or that most of the entry's ids share. 36 of the entities with a
  YAML id have had more than one name. `tests/test_entity_id_releases.py` loads what each of the 80 releases up to
  0.1.80 left behind, recorded by running that release, and moves it to the YAML package's ids and back.
- **The package's 2025 file moves too.** 110 of its 126 sensors have a counterpart, and twelve of those had another id
  or unique id then (`custom_components/sungrow_modbus/former_yaml.py`), matched by register, scale, unit and state
  class: its `system_state` is register 13000 and its `running_state` is register 13001, the power flow status. Where a
  house ran both files, the current one's id is taken. What stays behind, with the reason: `doc/migration.md`
  (`tests/test_yaml_2025.py`).
- **What the switch leaves is named on its page**: an id the owner typed, or a target another entity holds.
- **An orphan of the YAML package belongs to no config entry.** A registry entry that does is another
  integration's, also while it is disabled and has no state, so it is never removed to free an id
  (`custom_components/sungrow_modbus/migration.py`).
- **An entity disabled by the integration's default is enabled when it takes over one the YAML package had on**;
  one its owner disabled stays so (`tests/test_entity_id_releases.py`).
- **Both directions are reversible.** A rename moves the row, so the round
  trip returns history to the legacy id. Where that id is still occupied,
  archive the occupant under another name first. Nothing is copied and
  nothing is deleted. There is no raw-state import API, so staging history in
  a temporary copy is not possible, and not needed.
- **Every ported entity keeps the unit class and `state_class`** of the YAML
  entry it replaces. With the unit class wrong, long-term statistics freeze
  flat, repeating the last value forever, while raw history keeps filling, so
  nothing looks broken. `scripts/generate/tables/legacy_entities.py` records
  both, and the generated descriptions take them from it; every hand-written
  description with a legacy id (`sensor_descriptions.py`, `history_descriptions.py`)
  is held to its row's name, id, unit, device class, state class and platform by
  `tests/test_legacy_entities.py`.
- **The unit itself is kept too**, which is what InfluxDB files a point under
  (its measurement). Of the 347 legacy rows only
  `sensor.daily_consumed_energy_filtered` differs, declaring no unit where
  the integration has `kWh`; it is a `filter` sensor, which takes its
  source's unit at runtime (`homeassistant/components/filter/sensor.py`), so
  its points were in `kWh` already. Compared row by row:
  `scripts/generate/tables/legacy_entities.py` against `doc/entity_names.md`.
- **Each new id beside the YAML id it replaces**, for a user moving dashboards or an InfluxDB: `doc/entity_ids.md`,
  generated from the migration's own claims (`scripts/helpers/review_names.py --ids`).
- **An id the integration changes is reported, not followed outside Home Assistant**: the options switch and a fresh setup
  beside recorded YAML history each record old and new id, raise the `ids_changed` repair and put the list in the entry's
  diagnostics download (`id_changes`), which `scripts/helpers/influx_migration.py --pairs` reads
  (`custom_components/sungrow_modbus/id_changes.py`, `tests/test_id_changes.py`).
  **A switch made before the integration kept the list is not in it**: gerd's options switch to device-scoped ids
  (2026-11-25, 119 renamed, six by hand) left no pair; his download after the update to 0.1.88 lists only the 40
  `fresh_beside_yaml` ids whose recorder history still sits under the old id, stamped with that restart, while his
  InfluxDB series are split for all of them ([the update](../sources/sites-preview-update-2026-12-25-summary.md)).
  `influx_copy.py --pairs` therefore also takes a file of `old -> new` lines, derived from `doc/entity_ids.md` and kept
  to the new ids that exist, and reads several files older first (`tests/test_influx_copy.py`); the influx skill says
  when (`skills/sungrow-influx-migration/SKILL.md`, step 1).
- **Deleting an entry and adding it again keeps the ids**: Home Assistant gives a returning unique id its deleted
  entity's id (`deleted_entities`, kept 30 days) and the device its area. Measured on the switch from the preview
  channel at bar12: 285 of 286 ids back, the one missing an entity the release does not create there
  ([the switch](../sources/bar12-preview-switch-2026-12-26-summary.md)).
- **On a 4 GB host, an unpaced copy pair after pair got InfluxDB killed for memory** after eight minutes (gerd's,
  1.13.2 with 152 old shards on the in-memory index), and Home Assistant lost the events of those seconds. The copy now
  goes window by window, every pair in a 7-day window (one shard) before the next, and is paced on a small host
  (`V1.copy_all` in `scripts/helpers/influx_copy.py`, `tests/test_influx_copy.py`). **That was not enough there**: the
  first-point query of each series in a row got it killed again before a window was written, with swap already full
  ([the copy](../sources/gerd-influx-copy-2026-12-26-summary.md)). A host without memory to spare is no place for the
  copy as it stands.
- **Copying InfluxDB history across a move** (`scripts/helpers/influx_copy.py`, `tests/test_influx_copy.py`), first run on a
  maintainer installation's InfluxDB 1.x after a move to device-scoped ids: where a pre-release had run beside the YAML
  package, every new series starts weeks before the move, so old and new overlap; the recorder had archived the
  pre-release's rows at the move (`_archive`), InfluxDB keeps them under the new id. Copying up to the new series' first
  point overwrites nothing. An old series can also sit in more than one measurement: earlier package versions filed some
  sensors under another unit (a current under `V`), and those points go to the new series' measurement. Both the old unit's and
  the new unit's points then land in one measurement, so a window is complete only with both counted. The package's
  binary sensors are often not in InfluxDB's `include`, so their new ids get no points and the cut-off is the id change.
  A fast copy over years outruns 1.x's cache flushing: every old shard written keeps its write cache until idle for
  10 minutes, so the server grows by gigabytes and can be killed for memory; it replays the writes on restart. The
  cut-offs are therefore fixed in a plan file before the first write, and a rerun resumes window by window.
- **For a user's assistant**: `skills/sungrow-migration/SKILL.md` (state, leftovers), `skills/sungrow-influx-migration/SKILL.md` (`influx_copy.py`) and
  `skills/sungrow-install/SKILL.md` hand this page's knowledge to an agent helping one owner. They are fetched by raw URL
  from the README and `llms.txt`, not installed: an agent given only the repository link loads no skill by itself.

- **Adoption on a production instance** held at [gerd](../entities/installation-gerd.md)'s: 150 ids
  adopted from `restored` placeholders, and the ids an older YAML package version had taken stayed `_2`, as they were under the YAML
  ([the source](../sources/gerd-ha-migration-2026-11-21-summary.md); the cause is corrected in
  [the switch](../sources/gerd-entity-id-switch-2026-11-25-summary.md)).
- **The switch to device-scoped ids carried the statistics there** (119 renames), but left out the six adopted `_2` ids (the switch
  moves such a number with the rest, `tests/test_entity_id_switch.py`), and the
  Energy dashboard's cost sensors needed a restart after its preferences were saved
  ([the source](../sources/gerd-entity-id-switch-2026-11-25-summary.md)).
- **A gap of more than ten days in the old series restarts each lifetime counter's sum at 0.** Home
  Assistant continues a sum from the short-term table, which keeps ten days; with no row there it
  starts again, and the Energy dashboard shows the first hour as minus everything the series had built
  up. The ids and the history are right, only the sum is not continuous, and `validate_statistics` says
  nothing. `recorder/adjust_sum_statistics` repairs it
  (`doc/integration_migration.md`, the section on the Energy dashboard). The integration finds the
  restart in each adopted counter's first new hour and raises a Repairs issue whose confirm makes
  that adjustment; it writes nothing before the confirm (`custom_components/sungrow_modbus/energy_sums.py`,
  `tests/test_energy_sums.py`). On a copy of a production database after such a gap it named every
  restarted counter, and the confirm made each continuous (T-050 (Migration at production scale)).
- **A recorder that gives no answer is not one that holds no history.** `migration._async_query_history` returns
  `None` where the database would not answer (a recorder that is not set up answers: none). Setup waits
  (`ConfigEntryNotReady`) only while a claim depends on the answer: the entry's style claims, its slot is known, and an
  entity it will create is neither registered nor matched by a registry entry of the package's
  (`migration.async_claim_needs_history`); an installation whose entities are all registered never waits. The setup
  question is still asked, and says it could not check (`ids_history_unknown`). A switch of ids is not planned
  (`RecorderSilentError`): the options flow ends without a change, and a move left to finish at setup stays for the
  next one. `tests/test_recorder_silence.py`.
- **The recorder can know an id by its statistics alone.** It drops an id from `states_meta` once the id's last
  state is purged (`purge_keep_days`, ten days by default) and keeps its long-term statistics for good, and it refuses
  a statistics rename into such an id like any other. So whether an id has history is asked of both tables: setup then
  offers a package that is long gone, with its registry entries deleted, and the switch continues or archives such a
  series instead of renaming into it (`custom_components/sungrow_modbus/migration.py`,
  `tests/test_entity_id_switch.py`, `tests/test_config_flow_migration.py`).
- **A registry entry's `created_at` is not when it took its id.** The registry hands a removed entry's
  creation time back when the same unique id is created again, so after a later switch to legacy ids, or a
  deleted and added config entry, the first new hour is counted from the switch or the config entry instead
  (`custom_components/sungrow_modbus/energy_sums.py`).
- **An id can be held without a registry entry**: a YAML entity without a unique id, a template sensor for
  one. The registry calls the id unregistered, a rename into it raises, and a claim gets `_2`; so such an id is
  left to its holder (`custom_components/sungrow_modbus/migration.py`, `tests/test_entity_id_switch.py`).

- **It holds at the size of real houses.** On local copies of two production databases, the simulator as the inverter:
  a first setup after a long gap, and the switch to the YAML package's ids and back, each took about a second, left
  every older statistics row as it was, and carried the lifetime sums on where there was no long gap
  (T-050 (Migration at production scale)).

A house with more than one inverter: see [the legacy slot](legacy-slot.md).
