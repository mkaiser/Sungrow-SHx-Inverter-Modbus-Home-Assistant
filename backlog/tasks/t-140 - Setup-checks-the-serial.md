---
id: T-140
title: Setup checks the serial
status: Ready
assignee: []
created_date: '2026-12-01T06:24:00Z'
updated_date: '2026-12-01T09:34:00Z'
labels:
  - integration
  - agent
milestone: m-0
dependencies: []
ordinal: 46000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide whether setup refuses an entry when a different device answers at its address.

Found by T-127 (Code review round), unit Integration: setup and flows. Reconfigure and move refuse a different serial (wrong_device); setup does not: __init__.py _async_read_identity (about line 271) and _async_setup_wallbox (about 520, via own_serial) use whatever answers at the stored address. In a two-inverter house whose DHCP swaps the addresses, entry A polls inverter B, creates B's unique ids under A with A's stored legacy slot, and collides with B's own entry; a wallbox entry adopts another wallbox the same way.

Options:
1. Compare the serial read with entry.unique_id and raise ConfigEntryNotReady with a translated 'a different device answers here' (retried; recovers when the address comes back).
2. The same with ConfigEntryError (no retry; the owner reconfigures).
3. As now.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-01: decided by the maintainer: ConfigEntryNotReady with a translated 'a different device answers at this address' (the serial by stand-in only, never the real one), for the inverter entry (_async_read_identity) and the wallbox entry (own_serial); nothing is created, Home Assistant retries, and DHCP discovery moving the entry to the inverter's new address recovers it.
<!-- SECTION:NOTES:END -->
