---
id: T-197
title: SG export limit read
status: Hands
assignee: []
created_date: '2026-12-14T10:01:49Z'
updated_date: '2026-12-18T15:04:22Z'
labels:
  - inverter
  - agent
milestone: m-4
dependencies: []
priority: medium
ordinal: 79000
requires:
  - "hands: an SG owner's export limit setting beside a reading (devices-wanted row 15)"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Read the SG's export limit, holding 5010 (switch, 0xAA/0x55), 5011 (value) and 5015 (ratio, 0.1 %), read only: Sungrow's SG protocol V1.1.85 documents them for the SG2.0-10RS, RS-L2, SG3.0-25RT and RT-P2 where a smart meter is wired to the inverter (.wiki/raw/sg-protocol-v1-1-58-and-v1-1-85.md); the map (src/sungrow_modbus/string_inverter/registers.py) reads 5007/5008 only.

First settle 5011's scale: V1.1.85 says 0.01 kW, V1.1.58 prints no unit, and the SG10RT's diagnosis reads 866 (8.66 kW or 866 W). Ask in the diagnosis thread for an owner's export limit setting beside a reading, through device-diagnosis/devices-wanted.md's Most wanted, never from a named person. Writing waits for a watched write (firmware gating).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-14 12:16 CET: created from T-193 (SG protocol V1.1.58); not started. Next: a Most wanted entry in device-diagnosis/devices-wanted.md asking for an SG owner's export limit setting beside a reading, to settle 5011's scale.

2026-12-18 CET: devices-wanted row 15 asks for an SG with an export limit set, its value as the owner sees it, beside the standalone diagnosis's dump. The one reading fits neither unit: SG10RT 5011 = 866 with 5015 = 69.9 % (6.99 kW of 10 kW), noted on the SG-RT page. Entities wait for that answer. Next: a diagnosis answering row 15.
<!-- SECTION:NOTES:END -->
