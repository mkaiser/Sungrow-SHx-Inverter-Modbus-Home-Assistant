---
id: T-327
title: Area renames legacy ids
status: Done
assignee: []
created_date: '2026-12-28T15:44:55Z'
updated_date: '2026-12-28T21:39:30Z'
field_updated_at:
  content: '2026-12-28T21:39:30.358Z'
  status: '2026-12-28T21:39:30.358Z'
labels:
  - migration
  - agent
  - legacy-ids
  - upstream
milestone: m-0
dependencies: []
priority: high
type: bug
ordinal: 182000
workflow_history:
  - at: '2026-12-28T15:44:56Z'
    status: Decision
  - at: '2026-12-28T21:39:30Z'
    from: Ready
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Keep the legacy ids when Home Assistant's "Name and assign" screen renames every entity of a device that gets an area or a name at setup (#834).

Measured in Home Assistant 2026.12.3's frontend (home-assistant-frontend 20261125.7, step-flow-create-entry, _flowDone): when the owner sets an area or a device name on the create-entry screen, the dialog updates the device, then calls config/entity_registry/get_automatic_entity_ids for every entity of that device and renames each to the automatic id (area + device + name), without asking. The integration had claimed the legacy ids (entity_ids = migrate, setup's claim), and all 269 were moved to sensor.<area>_<device>_<name> right after. History moves with a registry rename, so nothing is lost, but every dashboard and InfluxDB series keyed by the legacy id breaks.

Recovery today: Configure -> device-scoped -> YAML package's ids (two switches), because re-choosing the stored style is skipped (options_flow.py:175, user_input[CONF_ENTITY_IDS] != self._entity_id_style()). The reporter's round trip moved 164 back; ids the owner had renamed before stay.

Options, for the maintainer:
1. Re-choosing "The YAML package's IDs" while it is the stored style plans and runs the move again where entities are off their legacy ids (small; makes the recovery one step).
2. Detect: listen to entity registry updates of this entry's entities; where an entry on migrate sees its claimed legacy ids renamed, raise a repair whose fix moves them back (not reverted automatically: the owner may mean it).
3. Upstream: an issue at home-assistant/frontend that the create-entry screen regenerates ids an integration set on purpose; drafted for the maintainer.
4. Docs: doc/integration_migration.md says not to set an area on that screen when keeping the old ids, until 1-3 land.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-28 16:48 CET (save): analysed, Decision asked (options 1-4 in the description; recommended 1, 2, 4, and 3 if the maintainer posts it). Drafts in tmp/replies.md: #834 reply and a home-assistant/frontend issue, unposted. Not verified: whether the device page asks before renaming ids on an area change alone.

2026-12-28 17:18 CET (save): maintainer asked whether old ids should be supported on a fresh install; answered that #834 is not a fresh Home Assistant (YAML history, the flow asks only when it finds the package's entities), so it is the migration case. Recommended the minimal fix now (doc note, re-choosing the stored style moves again), the repair only if more reports come. Awaiting the decision. T-328 (Inverter clock sensor) filed; simulator and scratch HA stopped.

2026-12-28 17:54 CET: a fix at the root, proven in a throwaway test: where an entity on entity_ids = migrate is registered on its legacy id, set entity.entity_id to it before the platform adds it. Home Assistant then stores it as suggested_object_id, and config/entity_registry/get_automatic_entity_ids (what 'Name and assign' and 'Recreate entity IDs' ask) answers the legacy id itself, whatever area or device name is set; without it sensor.total_pv_generation became sensor.<area>_<device>_total_pv_generation. A display name the owner sets still wins. To mind: object_id_base is then None, which migration._automatic_id, async_plan_id_switch(only=...) and id_changes.async_finish_move read, so a later switch to device-scoped ids must take the English name itself; only on 'migrate', never on 'move'. The device page asks before it recreates ids (read in frontend 20261125.7). Recovery for those already renamed: let the options page show what the entities are on instead of the stored word, so choosing the YAML ids is one step; no repair needed then. Second gap found by reading: on the default (move) the same screen renames the ids after id_changes was written, so the list in the diagnostics download names ids that no longer exist, and an InfluxDB copy skips them; the list should follow a rename. Decisions asked.

2026-12-28 18:00 CET: pushed state bfc748e; the findings are on the wiki page legacy-id-adoption (uncommitted, with log.md). Waiting for the maintainer's four decisions on T-327 (Area renames legacy ids), T-329 (Split YAML history) and T-328 (Inverter clock sensor); then built in that order.

2026-12-28 21:44 CET: decided by the maintainer: as proposed (the preset id, the one-step recovery in the options, the id list follows a rename).

2026-12-28 21:56 CET: built. Entities on an adopted id preset it (runtime_data.adopted_ids); the options page tells a renamed entry by its raw sensors, because a majority over all entities misread a house with only part of the package; id_changes keeps each entity's key and follows renames. 183 tests of ids and migration green; not tried in a running Home Assistant with the real screen.

2026-12-28 22:45 CET: built in 23afb0a, full gate green. Not tried in a running Home Assistant with the real Name and assign screen.
<!-- SECTION:NOTES:END -->
