---
id: T-170
title: iHomeManager by address
status: Ready
assignee: []
created_date: '2026-12-10T09:52:05Z'
labels:
  - integration
  - agent
milestone: m-0
dependencies: []
ordinal: 55000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Let the manual form of Add integration take an iHomeManager (or a Logger) by its address and port.

Evidence: Jellyneck, on Discord, 2026-12-10: the network search offers their iHomeManager; its address with port 504, typed by hand because another client holds 502 and 503, adds an inverter and a battery instead. async_step_manual (custom_components/sungrow_modbus/config_flow.py) only runs _async_probe, the inverter's, at the typed unit id. An entry at unit 247 cannot be moved to another port either (async_step_reconfigure aborts with unit_247_entry).

Plan: in async_step_manual ask _async_probe_unit_247 at the typed address and port too, and where it answers offer that device as the search does. Where an inverter answers there as well, let the owner choose: an iHomeManager passed an inverter through twice now (.wiki/wiki/entities/device-ihomemanager.md), and what it passes on is not a reading to trust. Decide whether reconfigure may change the port. Tests: typed address with 247 alone, with both, with neither. Other sessions edit config_flow.py: re-read it first.
<!-- SECTION:DESCRIPTION:END -->
