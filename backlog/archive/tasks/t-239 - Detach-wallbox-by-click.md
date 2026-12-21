---
id: T-239
title: Detach wallbox by click
status: Go
assignee: []
created_date: '2026-12-21T16:48:19Z'
labels:
  - wallbox
  - agent-live
milestone: m-0
dependencies: []
priority: medium
ordinal: 102000
workflow_history:
  - at: '2026-12-21T16:48:19Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Test whether a click in Home Assistant can detach the wallbox from its inverter and attach it again, by writing the inverter's register 33539 (Charger access port) over Modbus.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-21 CET: asked for by the maintainer: "Test A click may still be possible to (de-) tach the wallbox from inverter". Long term they want gerd's wallbox not managed by the inverter, for finer control.

Known: 33539 reads 161 (RS485-1), 162 (RS485-2) or 85 (Off); iSolarCloud's installer settings detach (Off) and attach again (RS485-1) with nothing else changed (`.wiki/wiki/entities/register-33539.md`). Over Modbus only 160 was ever written, twice, on the cable: refused with 0x04. 160 is none of the known values, and this inverter also answers 0x04 to a value out of range. So whether it takes 85 and 161 is open.

Can be done over the VPN, with no car and nobody on site. Steps:
1. Before: gerd agrees; the maintainer is at hand with the installer's iSolarCloud as the way back; no car (control pilot 21312 near 11.9 V); gerd's Home Assistant entries disabled for the run; both the inverter's cable and the WiNet-S reachable. Write over the cable only: a 0x04 through a dongle settles nothing.
2. Save 33538-33550, and the wallbox's 21203, 21204, 21211, 21212, 21298, 21299 to a file first.
3. Write 161, the value it holds: does it take any write at all?
4. Write 85 whatever step 3 said. Read it back on a fresh session; unit 3 through the WiNet-S should stop answering (two reads, 90 s apart).
5. Write 161. Read it back on a fresh session; unit 3 should answer again within a minute or so, and the app show the charger online.
6. Compare with the file of step 2. If 161 is refused after 85 was taken: *Charger access port* back to RS485-1 in iSolarCloud, before leaving. Until then a car plugged in would charge at the offline current (32 A there).
7. Findings to `.wiki/raw/` before anything else, then the register's page.

If 85 and 161 are both refused: a click is not possible this way, and the integration can only explain the iSolarCloud path. If both are taken: a control behind a capability confirmed on that firmware, built only once T-240 (Standalone tests at gerd's) shows that a detached wallbox can be controlled.

2026-12-21 18:00 CET: done at gerd's over the VPN, his OK given. 161, 85 and 161 were each taken over the cable; 85 detached the wallbox, 161 attached it again within 66 s, nothing else changed (`.wiki/raw/gerd-wallbox-detach-2026-12-21.md`). His entries are enabled again, the tunnel is down. The control itself waits for T-240 (Standalone tests at gerd's).
<!-- SECTION:NOTES:END -->
