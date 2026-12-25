---
id: T-266
title: Module cells by default
status: Done
assignee:
  - '@claude'
created_date: '2026-12-25T22:49:22Z'
updated_date: '2026-12-25T23:18:59Z'
field_updated_at:
  status: '2026-12-25T23:18:59.905Z'
  assignee: '2026-12-25T23:05:21.546Z'
  content: '2026-12-25T23:18:59.905Z'
labels:
  - battery
  - agent
milestone: m-0
dependencies: []
priority: medium
ordinal: 124000
workflow_history:
  - at: '2026-12-25T22:49:22Z'
    status: Ready
  - at: '2026-12-25T23:05:21Z'
    from: Decision
    status: WIP
  - at: '2026-12-25T23:18:59Z'
    from: WIP
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide whether the SBR per-module highest and lowest cell voltages are enabled by default, now that they are created only for fitted modules on a path that answers (#827).
<!-- SECTION:DESCRIPTION:END -->

## The question

#827 asks for each SBR module's minimum and maximum cell voltage. They exist
(`custom_components/sungrow_modbus/battery_descriptions.py`, `MODULE_DESCRIPTIONS`), diagnostic and
`entity_registry_enabled_default=False`.

Already decided by values, not by default:
- created only for `SbrBatteryModules.fitted_modules` (`cell_type_module_n` non-zero; an empty slot reads 0 V);
- not at all where the block is refused (a WiNet-S answers exception 2 for cells and modules).

What disabled buys (`entry_subdevices._module_entity_enabled`): the module block (unit 200, 10765-10788) is
not polled until one is enabled, and 2 x fitted modules (up to 16) sensors at 60 s stay out of the recorder.
`quality_scale.yaml` (entity-disabled-by-default) names them as one of the two raw diagnostics that start disabled.

Evidence that it answers: the per-module readings of an anonymous SBR128 (four modules, 3.2452-3.2507 V,
`...-anon-37645774452-battery-sbr128-meter-direct-lan.json`), and 24 direct diagnoses before.

## Options

1. Enabled by default where the block answered at setup (recommended): one read of ~24 registers a minute on
   the pack unit, already proven on every direct path; owners who ask (#827, GalKar on #786) see them without
   hunting. The quality_scale comment changes with it. Existing registry entries keep their state.
2. Keep disabled, and say in the reply where to enable them.

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-25 23:56 CET: filed from #827; recommendation option 1 (enabled where the block answered), awaiting the maintainer. Reply to #827 drafted in tmp/replies.md, not posted. Uncommitted: none.

2026-12-26 00:25 CET: maintainer chose option 1. Module cell entities enabled by default (battery_descriptions.py); entry_subdevices._module_entity_enabled counts an entity not yet in the registry as enabled, so a first setup polls the block; entry_migration minor version 5 enables the ones the integration disabled, not the owner's (HA reloads the entry once 30 s later). quality_scale.yaml, review_names.py -> doc/entity_names.md, wiki SBR page. Tests: test_battery_entities, test_entry_migration.
<!-- SECTION:NOTES:END -->
