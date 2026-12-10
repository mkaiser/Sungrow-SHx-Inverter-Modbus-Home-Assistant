---
id: T-164
title: Translate state texts
status: Ready
assignee: []
created_date: '2026-12-10T05:47:39Z'
labels:
  - integration
  - agent
milestone: m-3
dependencies: []
ordinal: 49000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Give the enum sensors that still show English text in every language translated states, as the running state has on device-scoped ids: the SG running state, the wallbox's and the iHomeManager's.

Their values are English sentences, so a German installation reads English on its device page and dashboard. The running state shows the way (`SungrowRunningStateSensor` in `custom_components/sungrow_modbus/sensor.py`, labels from `option_labels` in `scripts/generate/descriptions.py`): a key as the state, the label in both languages, and the YAML package's text kept on legacy ids. The state's value changes for whoever compares it in an automation, so it belongs before the release, not after, and is named in the release notes.
<!-- SECTION:DESCRIPTION:END -->
