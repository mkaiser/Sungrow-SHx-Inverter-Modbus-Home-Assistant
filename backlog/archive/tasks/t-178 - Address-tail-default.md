---
id: T-178
title: Address tail default
status: Done
assignee:
  - '@claude'
created_date: '2026-12-12T18:46:59Z'
updated_date: '2026-12-12T20:09:26Z'
labels:
  - diagnosis
  - agent
  - privacy
milestone: m-0
dependencies: []
ordinal: 62000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide whether the options pages' *publish address* box may default to on while it sits in a collapsed section.

Found in the code review of Integration: setup and flows. `config_flow_schemas._testimony_schema` and `options_flow.async_step_wallbox` / `async_step_ihomemanager` show `CONF_PUBLISH_ADDRESS` with `default=True`, inside a section that starts collapsed. The comment beside it argues the box is permission because it is on the screen and can be cleared; collapsed, it is not on the screen. An owner who opens Configure to change a poll interval and submits stores `publish_address: True` without having seen it, and the next diagnosis carries the address's last two octets. Never opened, the runs default to False (`diagnosis_settings._SAID`: 'no address goes out'), so the two defaults disagree.

Options:
1. Default False on every form (recommended): one default everywhere, a tick is a deliberate act; costs the four-documents-from-one-house disambiguation for owners who never tick it.
2. Keep True, open the diagnosis section by default: the box is seen, but the section the page wants folded is unfolded for everybody.
3. Keep as is: the comment beside the field must then stop claiming it is on the screen.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-12 CET: the maintainer chose option 2: keep the default on, open the diagnosis section unfolded so the box is seen before saving.

2026-12-12 CET: done. options_flow.DIAGNOSIS_SECTION ({'collapsed': False}) opens the diagnosis section on the inverter's, the wallbox's and the iHomeManager's options pages; the default stays on. Comment in config_flow_schemas, doc/integration_options.md and the wiki's serial-anonymization updated. Test: tests/test_options_diagnosis_section.py (3 kinds), fails with the change reverted.
<!-- SECTION:NOTES:END -->
