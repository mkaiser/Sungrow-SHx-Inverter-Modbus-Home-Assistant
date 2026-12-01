---
id: T-148
title: Name review covers all
status: Done
assignee:
  - '@claude'
created_date: '2026-12-01T07:00:00Z'
updated_date: '2026-12-01T07:43:00Z'
labels:
  - tooling
  - agent
milestone: m-0
dependencies: []
ordinal: 54000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Make doc/entity_names.md list every named entity.

Found by T-127 (Code review round), unit Generators and helpers. scripts/helpers/review_names.py BUTTONS is a hand-kept list of two diagnosis buttons, while descriptions.names() names everything in DIAGNOSIS_ENTITIES, ROUTE_ENTITIES and CONTROL_ENTITIES: about 20 named entities (the diagnosis mode select, the clear buttons, progress and status sensors, the recording switch, sensor.connection, binary_sensor.controls_held_by_test) are missing from the sheet whose docstring says leaving them out is 'the one thing this must not be'. _descriptions() also lacks BUTTON_DESCRIPTIONS. Fix: build the rows from those three tuples, add (INVERTER, 'button', BUTTON_DESCRIPTIONS), make gen. Also: descriptions.py's YAML scan-interval path (TIER_NAMES, _registers, _component, _component_of) gives the same component as _component_declaring for all 43 write fields and can go.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-01 08:43 CET: done. review_names builds the description-less rows from DIAGNOSIS_ENTITIES, ROUTE_ENTITIES and CONTROL_ENTITIES (plus the SG's Start and Stop) and reads BUTTON_DESCRIPTIONS; doc/entity_names.md gains 19 entities. descriptions.py's scan-interval component path (TIER_NAMES, _registers, _component, _component_of) is gone, gen-check unchanged.
<!-- SECTION:NOTES:END -->
