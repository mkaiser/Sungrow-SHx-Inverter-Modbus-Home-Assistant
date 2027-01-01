---
id: T-373
title: Legacy rows test
status: Done
assignee:
  - '@build-t373'
created_date: '2027-01-01T05:27:33Z'
updated_date: '2027-01-01T09:25:45Z'
field_updated_at:
  status: '2027-01-01T09:25:45.752Z'
  assignee: '2027-01-01T09:06:34.892Z'
  content: '2027-01-01T09:25:45.121Z'
labels:
  - migration
  - agent
  - legacy-ids
milestone: m-0
dependencies: []
priority: medium
ordinal: 222000
workflow_history:
  - at: '2027-01-01T05:27:36Z'
    status: Ready
  - at: '2027-01-01T09:06:34Z'
    from: Ready
    status: WIP
  - at: '2027-01-01T09:25:45Z'
    from: WIP
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide whether a test holds the hand-written descriptions (sensor_, battery_, wallbox_descriptions.py) that carry a legacy_unique_id to their row in scripts/generate/tables/legacy_entities.py: name, entity id, unit, device class, state class and platform.

Found by the code review of the integration's entities (2027-01-01): AGENTS.md (*Do not hand-edit*) and backlog/recurring/review-code.md (*Traps*) say no test holds sensor_descriptions.py to the YAML package, so a changed unit or state_class there detaches somebody's statistics with nothing failing. A throwaway comparison of all 99 hand-written descriptions with a legacy unique id against their rows found no difference today, so the test would pass as it stands.

Options:
1. Add the test (tests/test_legacy_entities.py): every hand-written description with a legacy_unique_id matches its row on legacy_name == name, slugify(legacy_name) == entity_id, unit, device class, state class and legacy_platform == layer. Then AGENTS.md's and review-code.md's 'held to the YAML package by no test' become 'held by tests/test_legacy_entities.py', and the review trap shrinks to the address and scale. Recommended: it guards the hard constraint on entity ids and state classes for the cost of one test.
2. Keep review as the only guard, as now.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2027-01-01 09:45 CET: maintainer's decision: option 1, add tests/test_legacy_entities.py; then update AGENTS.md (Do not hand-edit) and backlog/recurring/review-code.md (Traps) to say the descriptions are held by it, the trap narrowing to address and scale.

2027-01-01 10:20 CET: built. tests/test_legacy_entities.py now holds every hand-written description the migration claims a legacy id for (144: 99 in sensor_descriptions.py, 45 in history_descriptions.py) to its row: legacy_name, the claimed entity id (migration.legacy_entity_id, Home Assistant's slugify), unit, device class, state class, legacy_platform == layer; a mismatch names the description and the field. All 144 match. Planted a Wh unit in a scratch copy of the tree: the test failed naming sensor.daily_battery_charge and the field. AGENTS.md (Do not hand-edit), backlog/recurring/review-code.md (Traps) and the wiki's legacy-id-adoption page say so now; review keeps addresses and scales. Gate: make test 16574 passed, 1 skipped; make check stopped at ruff on another builder's uncommitted src/sungrow_modbus/sweep.py (T-366 (Busy answer in sweep)), mypy clean. The generated number descriptions carry a device class their template rows lack (no statistics, the generator's business), not held here.
<!-- SECTION:NOTES:END -->
