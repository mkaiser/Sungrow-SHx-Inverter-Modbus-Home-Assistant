---
id: T-200
title: Writable EMS heartbeat
status: Decision
assignee: []
created_date: '2026-12-18T13:25:58Z'
labels:
  - integration
  - person
milestone: m-1
dependencies: []
priority: low
ordinal: 81000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide whether register 13080 (External EMS heartbeat) becomes a writable number, as fortem-advisory asks in #808, so a charge an EMS starts through 13050-13052 ends at the inverter when Home Assistant stops writing. Measured on P020 only (.wiki/wiki/entities/register-13080.md); a control needs a watched write per firmware, and the maintainer withdrew timed-charge actions as beyond Modbus status and command, which a plain number is not.
<!-- SECTION:DESCRIPTION:END -->
