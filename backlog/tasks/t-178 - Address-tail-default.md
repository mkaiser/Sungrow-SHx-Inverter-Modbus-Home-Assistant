---
id: T-178
title: Address tail default
status: Decision
assignee: []
created_date: '2026-12-12T18:46:59Z'
labels:
  - diagnosis
  - agent
  - privacy
milestone: m-1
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
