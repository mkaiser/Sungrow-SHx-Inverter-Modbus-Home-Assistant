---
id: T-222
title: Migrate from 2025 file
status: Done
assignee:
  - '@t050-session'
created_date: '2026-12-20T16:31:57Z'
updated_date: '2026-12-20T16:59:40Z'
field_updated_at:
  content: '2026-12-20T16:59:40.428Z'
  status: '2026-12-20T16:59:40.428Z'
labels:
  - migration
  - agent
  - legacy-ids
milestone: m-3
dependencies: []
priority: high
ordinal: 90000
workflow_history:
  - at: '2026-12-20T16:31:57Z'
    status: WIP
  - at: '2026-12-20T16:59:40Z'
    from: WIP
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Make the move from the YAML package's 2025 file (branch archive/2025-legacy) work as it does from the current one.

A trial with that file's entities and history: one inverter keeps 102 of 126 sensors. Two inverters are unsafe: the 2025 second-inverter file ends its names in ' 2' and its unique ids in '_2', which LEGACY_SUFFIXES (custom_components/sungrow_modbus/migration.py) does not know, so both inverters are matched to the first one's slot.

Done when:
1. each inverter of a two-inverter 2025 house gets its own slot, by its recorded serial, and none where nothing ties it to one; tests cover it;
2. a sensor the 2025 file had under another id continues its history where unit, sign and meaning are the same, and the rest are listed with the reason;
3. doc/migration.md has a table for each path: the 2025 file, the current YAML file, a pre-release of the integration.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-20 17:41 CET: implemented, uncommitted: former_yaml.py (twelve renamed sensors), the slot _2, doc/migration.md, tests/test_yaml_2025.py (9 of 12 fail on the old code). Running: make check, log /tmp/y25/gate.log (last line: gate exit N). Next: gate green, commit (no push), archive.

2026-12-20 17:46 CET: the upgrade-path diagram doc/images/migration_paths.drawio.svg added and shown in doc/migration.md, after the gate had started: rerun tests/test_docs.py and tests/test_one_rule_one_home.py once it ends. Uncommitted: custom_components/sungrow_modbus/ (former_yaml.py, migration.py, id_changes.py, diagnostics.py, const.py), tests/ (test_yaml_2025.py, data/yaml_2025_entities.json, test_legacy_slots.py, test_migration.py), doc/migration.md and its image, doc/integration_migration.md, README.md, the two wiki pages legacy-id-adoption and legacy-slot with the log, backlog/recurring/review-docs.md, this task, backlog/SUMMARY.md. Next: gate (/tmp/y25/gate.log) green, commit (no push), archive, delete /tmp/y25.

2026-12-20 17:59 CET: done. make check: exit 0, 13133 passed; the documentation tests again after the diagram's last change. A sensor renamed since 2025 that is moved to device-scoped ids and back returns under the current file's id. Tested with the simulated inverter, not at a real 2025 house.
<!-- SECTION:NOTES:END -->
