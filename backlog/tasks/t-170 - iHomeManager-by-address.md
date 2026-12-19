---
id: T-170
title: iHomeManager by address
status: Verify
assignee:
  - '@claude'
created_date: '2026-12-10T09:52:05Z'
updated_date: '2026-12-18T22:16:50Z'
labels:
  - integration
  - agent
milestone: m-0
dependencies: []
priority: medium
ordinal: 55000
requires:
  - "event: Jellyneck, or anybody, adds an iHomeManager or a Logger by its address on 0.1.70 or later, once with port 504 and once without a port"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Let the manual form of Add integration take an iHomeManager (or a Logger) by its address and port.

Evidence: Jellyneck, on Discord, 2026-12-10: the network search offers their iHomeManager; its address with port 504, typed by hand because another client holds 502 and 503, adds an inverter and a battery instead. async_step_manual (custom_components/sungrow_modbus/config_flow.py) only runs _async_probe, the inverter's, at the typed unit id. An entry at unit 247 cannot be moved to another port either (async_step_reconfigure aborts with unit_247_entry).

Plan: in async_step_manual ask _async_probe_unit_247 at the typed address and port too, and where it answers offer that device as the search does. Where an inverter answers there as well, let the owner choose: an iHomeManager passed an inverter through twice now (.wiki/wiki/entities/device-ihomemanager.md), and what it passes on is not a reading to trust. Decide whether reconfigure may change the port. Tests: typed address with 247 alone, with both, with neither. Other sessions edit config_flow.py: re-read it first.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-10: built. The address form asks unit 247 at the typed address and port too (inside TLS on 516): alone there, it is added; beside an inverter, the owner picks. Reconfigure moves such an entry to an address or port where the same kind answers, and keeps its unique id, so entities and history stay. Tests: tests/test_unit_247_by_address.py. Live verification: Jellyneck adds their iHomeManager by its address and port 504 with the next release.

2026-12-18 CET (audit): T-173 (Address without port) merged in: where nothing answers on the typed port the form tries the other usual ones, and 516 last (tests/test_address_alone.py). One look proves both.
<!-- SECTION:NOTES:END -->
