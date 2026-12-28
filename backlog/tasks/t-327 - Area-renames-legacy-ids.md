---
id: T-327
title: Area renames legacy ids
status: Ready
assignee: []
created_date: '2026-12-28T15:44:55Z'
updated_date: '2026-12-28T15:48:12Z'
field_updated_at:
  content: '2026-12-28T15:48:12.476Z'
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
<!-- SECTION:NOTES:END -->
