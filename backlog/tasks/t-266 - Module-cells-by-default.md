---
id: T-266
title: Module cells by default
status: Decision
assignee: []
created_date: '2026-12-25T22:49:22Z'
labels:
  - battery
  - agent
milestone: m-1
dependencies: []
priority: medium
ordinal: 124000
workflow_history:
  - at: '2026-12-25T22:49:22Z'
    status: Ready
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
