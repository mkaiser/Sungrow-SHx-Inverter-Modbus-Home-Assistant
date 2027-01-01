---
id: T-354
title: Translation key references
status: Verify
assignee: []
created_date: '2026-12-31T02:05:00Z'
updated_date: '2027-01-01T15:59:22Z'
field_updated_at:
  status: '2026-12-31T07:05:02.043Z'
  content: '2027-01-01T15:59:22.946Z'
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
  - at: '2026-12-31T06:41:06Z'
    from: Ready
    status: WIP
  - at: '2026-12-31T07:05:02Z'
    from: WIP
    status: Verify
requires:
  - "event: the next release run, whose log shows no [TRANSLATIONS] duplicate warnings"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
The 1.1.0b1 release run (Verify and build, hassfest) warned that ten strings in strings.json repeat others and should be [%key:component::sungrow_modbus::...%] references: config.step.reconfigure, reconfigure_unit_247 and reconfigure_wallbox data.host/port/unit_id duplicate config.step.manual.data.*; options.step.init.data.entity_ids and options.step.promote.data(_description).entity_ids duplicate config.step.entity_ids.*; options.step.slot_unknown.description duplicates config.step.slot_unknown.description. Warnings only, the run passed. strings.json and translations/{en,de}.json are generated (scripts/generate/descriptions.py from scripts/generate/tables/), so the references go into the source there; check the German side resolves the same keys. Done when make hassfest and a release run show no [TRANSLATIONS] duplicate warnings, make gen-check green.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-31 08:05 CET: done on main. strings.json writes 25 copies as [%key:...%] references (the 10 the 1.1.0b1 run named and 15 more the newest hassfest finds); descriptions.py's new english target resolves them into en.json, and de.json takes the German of the text named, both byte-identical to before; the 25 German duplicates left german_texts.json. hassfest's own find_duplicate_strings, run against strings.json: 0 warnings. tests/test_strings_complete.py fails on a new copy; CI checks the english target. Local make hassfest cannot build now (the reference clone wants HA 2027.2, not on PyPI). Verify: the next release run's log shows no [TRANSLATIONS] duplicates.

2027-01-01 16:59 CET: proven. 1.2.0b1's release run (53064216508) ran hassfest (1 integration, 0 invalid) and its log has no [TRANSLATIONS] line.
<!-- SECTION:NOTES:END -->
