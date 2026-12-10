---
id: T-173
title: Address without port
status: Verify
assignee:
  - '@claude'
created_date: '2026-12-10T14:35:00Z'
labels:
  - integration
  - agent
milestone: m-0
dependencies: []
ordinal: 58000
requires:
  - "event: somebody adds an iHomeManager or a Logger by its address alone on the next release"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Find a device from its typed address alone, whatever port it serves.

The address form asked only the typed port, 502 by default, so a Logger on 503 or 516 and an iHomeManager whose 502 another program holds were not found, where the network search finds both.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-10: built. Where nothing answers on the typed port, the form tries the search's other ports, plain ones only where a connection opens, and 516 last; an answer that cannot be used (no serial, unknown model) ends it with its own error. The device address is not varied: a slave's 2 still has to be typed. Tests: tests/test_address_alone.py.
<!-- SECTION:NOTES:END -->
