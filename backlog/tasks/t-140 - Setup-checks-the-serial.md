---
id: T-140
title: Setup checks the serial
status: Done
assignee: []
created_date: '2026-12-01T06:24:00Z'
updated_date: '2026-12-01T10:54:00Z'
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

2026-12-01: built. Setup compares the serial read with entry.unique_id (_refuse_another_device in __init__.py), for hybrid and SG inverter entries in _async_read_identity and the wallbox entry after own_serial; iHomeManager and Logger entries have no serial-based unique id and are not checked, nor is an entry without a unique id. A mismatch raises ConfigEntryNotReady with exceptions.another_device_answers, naming both devices by stand-in (sungrow_modbus.diagnosis_document.stand_in). Tests: tests/test_init.py (matching loads; another serial stays SETUP_RETRY with no entities or devices, and no serial in the reason), tests/test_wallbox_entry.py (another wallbox is not adopted). test_sg_capability_test.py's entries now carry the serial their mock answers with.
<!-- SECTION:NOTES:END -->
