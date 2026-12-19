---
id: T-058
title: Renames outside HA
status: Verify
assignee:
  - '@claude'
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-12T14:55:58Z'
labels:
  - migration
  - agent
  - legacy-ids
milestone: m-4
dependencies: []
priority: high
ordinal: 3000
requires:
  - "event: the next release on the maintainer's Home Assistant raises the repair for its fresh entry"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
When an entity id changes, raise a repair naming the affected entities and linking the InfluxDB guide, with an export of old and new ids.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
**Renames and the databases outside Home Assistant**

The stores that do not follow the recorder -- InfluxDB and with it Grafana,
Prometheus, MQTT statestream, Node-RED -- get the print-only script
(`scripts/helpers/influx_migration.py`) and a guide a user follows or hands
to an AI assistant (`doc/influx_migration_llm_guide.md`, linked from
`doc/integration_migration.md`). There is no built-in path: the integration
cannot reach the user's InfluxDB, and versions, measurement settings and
downsampling differ per installation. The legacy-id adoption keeps ids, so
most users need neither.

**Decided by the maintainer, 2026-12-12:**
1. When an id changes, a repair names the affected entities, links the guide, and offers an export of old and new ids (the
   input the script and the guide need).
2. A rename after the release is announced in the changelog and by that repair.
3. The guide is tested against a real InfluxDB with YAML-era data: the maintainer's own, T-177 (Influx guide tested).

Was open: what the integration should do when an id does change (a repair naming
the affected entities and linking the guide; an export of old and new ids),
how a rename after release is announced, and whether a real InfluxDB with
migrated data is worth testing once the production copy exists (Release item
4). The guide has never run against a real InfluxDB.
**Implementation**

Where ids change today: the options flow's switch between legacy and modern ids (`async_switch_entity_ids`,
`custom_components/sungrow_modbus/migration.py`), and setup starting fresh beside YAML ids that still hold history
(`async_legacy_ids_with_history`). A renamed entity name in a release changes no existing id (`has_entity_name` names at
creation), only a fresh install's.

1. **Record each change**: old id, new id, when, why (switch to legacy, switch to modern, fresh beside YAML), in a store per
   entry, appended by both paths; nothing recorded where nothing moved.
2. **A repair** (`ids_changed`) per entry while the record is unacknowledged: how many ids changed, that Home Assistant's
   history followed or stayed (per path), that InfluxDB, Grafana, Prometheus, MQTT statestream and Node-RED keep the old ids,
   a link to `doc/influx_migration_llm_guide.md` and to `doc/entity_ids.md`, and where the export is. Acknowledged by a fix
   flow that only dismisses it; a later change raises it again.
3. **The export** is the entry's diagnostics download (`id_changes`): no new HTTP view, and a user already knows the button.
   `scripts/helpers/influx_migration.py --pairs <download>` reads the object ids from it instead of deriving them from a model
   name, so `_2` slots and hand renames come out right.
4. **The changelog**: the release skill's tag note lists every row `git diff <previous tag> -- doc/entity_ids.md` changes,
   under *Renamed entities*, saying that existing installs keep their ids.
5. Tests with the real recorder (`tests/test_recorder_migration.py` style): both paths record, the repair appears and is
   dismissed, the diagnostics carry the pairs, the script reads them.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-12: built. id_changes.py records old and new ids on the options switch and on a fresh setup beside recorded YAML history (once per entry), raises the ids_changed repair (dismissed by its fix flow), puts the list in the diagnostics download; influx_migration.py --pairs reads it; the release skill lists changed rows of doc/entity_ids.md in the tag note. tests/test_id_changes.py on a real recorder. Docs: integration_migration.md, influx_migration_llm_guide.md, architecture.md; wiki legacy-id-adoption. Left: T-177 (Influx guide tested) against a real InfluxDB.

2026-12-12: released in 0.1.72. Next: the repair on the maintainer's Home Assistant after updating to it (its entry started fresh beside the YAML history).
<!-- SECTION:NOTES:END -->
