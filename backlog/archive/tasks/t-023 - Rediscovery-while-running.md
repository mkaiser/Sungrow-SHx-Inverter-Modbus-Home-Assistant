---
id: T-023
title: Rediscovery while running
status: Done
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-01T11:17:00Z'
labels:
  - integration
  - agent
milestone: m-0
dependencies: []
ordinal: 7000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Should a battery or wallbox be looked for again while an entry runs?

Looking again costs sessions on an
inverter that grants few (`dynamic-devices` on the quality scale).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-01: decided by the maintainer: no background probing; a battery or wallbox is looked for again only on request -- a 'look for new devices' button on the inverter entry (or the existing reload). quality_scale.yaml's dynamic-devices states this as its reason.

2026-12-01: built. Button 'Look for new devices' (button.LookForNewDevicesButton, key look_for_new_devices, entity_category config) on every hybrid inverter entry in devices mode (not diagnostics-only, wallbox, unit-247 or SG entries); a press schedules a reload of the entry, refused while a capability test holds the controls (test_has_link). quality_scale.yaml dynamic-devices stays todo: the rule asks for automatic detection, which the maintainer declined. Docs: doc/integration_help.md, doc/architecture.md. Tests: tests/test_look_for_new_devices.py.
<!-- SECTION:NOTES:END -->
