---
id: T-202
title: Load adjustment beside EnergyBridge
status: Done
assignee:
  - '@claude-manuals'
created_date: '2026-12-18T21:40:02Z'
updated_date: '2026-12-18T21:56:52Z'
labels:
  - integration
  - agent
milestone: m-0
dependencies: []
priority: low
ordinal: 83000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide what the integration does with its load adjustment controls (registers 13002 and 13011) on an inverter with an EnergyBridge.

Sungrow's quick guide Ver13 says the bridge takes over the inverter's DO relay (NO on an SH5.0-6.0RS, NO2 on an SH8.0-10RS and SH5-25T) to drive its own breaker, the relay's original function being off (.wiki/wiki/sources/energybridge-datasheet-and-guide-ver13-summary.md). The integration offers the load adjustment select and switch there like anywhere else (scripts/generate/tables/writes.py). What a write does beside a bridge is untested; the guide implies nothing. The one bridge read (KuzonCode) has them disabled and off. Never test it on an owner's house without asking: the relay opens the house's grid breaker.

Options: 1. a sentence in doc/integration_help.md and the two entities' help (recommended: the guide says the function is off, and nothing measured contradicts it); 2. leave both entities out while a bridge answers at unit 3, which would remove existing users' entities.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-18 22:56 CET: the maintainer chose option 1. The note is in doc/integration_help.md, Known limitations; Home Assistant's entities carry no help text of their own to put it in, so the entities are unchanged.
<!-- SECTION:NOTES:END -->
