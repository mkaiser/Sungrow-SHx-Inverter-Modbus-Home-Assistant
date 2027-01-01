---
id: T-385
title: Evcc guide first start
status: Done
assignee: []
created_date: '2027-01-01T21:31:57Z'
updated_date: '2027-01-01T22:00:42Z'
field_updated_at:
  status: '2027-01-01T22:00:42.313Z'
  content: '2027-01-01T22:00:42.313Z'
labels:
  - docs
  - agent
milestone: m-4
dependencies: []
priority: low
ordinal: 225000
workflow_history:
  - at: '2027-01-01T21:31:58Z'
    status: Ready
  - at: '2027-01-01T22:00:42Z'
    from: Ready
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Say in doc/evcc.md what to choose in evcc's first-run questions (grid meter, PV, battery, wallbox) when evcc reads the inverter through Home Assistant.

AlleSchonWeg (discussion #794, 2027-01-01) read the guide as needing an extra physical meter, and did not know whether to answer evcc's first questions: the guide goes straight to *Add additional meter* and YAML. To add: no extra hardware; each of the three (grid, PV, battery) is added once with the Home Assistant template and its own usage; never evcc's Sungrow template. Check the wording against the current evcc's own screens before writing. The skill skills/sungrow-evcc/SKILL.md gets the same.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2027-01-01 23:00 CET: doc/evcc.md named *Add additional meter*, which is evcc's button for consumers; grid and solar/battery have their own (evcc's i18n and MeterModal.vue, 0.322.0). Corrected there and in skills/sungrow-evcc, with what the first start asks for and that no hardware is needed. Not clicked through in a running evcc.
<!-- SECTION:NOTES:END -->
