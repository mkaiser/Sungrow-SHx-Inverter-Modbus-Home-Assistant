---
id: T-354
title: Translation key references
status: Ready
assignee: []
created_date: '2026-12-31T02:05:00Z'
labels:
  - integration
  - agent
milestone: m-0
dependencies: []
priority: low
ordinal: 205000
workflow_history:
  - at: '2026-12-31T02:05:01Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
The 1.1.0b1 release run (Verify and build, hassfest) warned that ten strings in strings.json repeat others and should be [%key:component::sungrow_modbus::...%] references: config.step.reconfigure, reconfigure_unit_247 and reconfigure_wallbox data.host/port/unit_id duplicate config.step.manual.data.*; options.step.init.data.entity_ids and options.step.promote.data(_description).entity_ids duplicate config.step.entity_ids.*; options.step.slot_unknown.description duplicates config.step.slot_unknown.description. Warnings only, the run passed. strings.json and translations/{en,de}.json are generated (scripts/generate/descriptions.py from scripts/generate/tables/), so the references go into the source there; check the German side resolves the same keys. Done when make hassfest and a release run show no [TRANSLATIONS] duplicate warnings, make gen-check green.
<!-- SECTION:DESCRIPTION:END -->
