---
id: T-216
title: Silent unit at setup
status: Done
assignee:
  - '@claude'
created_date: '2026-12-20T08:33:46Z'
updated_date: '2026-12-20T09:55:17Z'
field_updated_at:
  status: '2026-12-20T09:55:17.290Z'
  assignee: '2026-12-20T09:34:18.244Z'
  content: '2026-12-20T09:55:17.290Z'
labels:
  - integration
  - agent
milestone: m-0
dependencies: []
priority: medium
ordinal: 92000
workflow_history:
  - at: '2026-12-20T08:33:46Z'
    status: Ready
  - at: '2026-12-20T09:34:18Z'
    from: Ready
    status: WIP
  - at: '2026-12-20T09:55:17Z'
    from: WIP
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Keep a unit nobody answers on from costing setup the devices that do answer.

Measured at gerd's on 2026-12-20 (.wiki/wiki/sources/gerd-silent-unit-2026-12-20-summary.md): through the proxy in front of his WiNet-S, the read of unit 200 held the link for about 20 s and the reads after it were lost, the pack at unit 2 and the wallbox at unit 3 among them. Setup asks in that order (`battery.probe_units`: 200, then 2; then `wallbox.probe_units`), so it can miss both. T-214 (Missed sub-device at setup) finds only a device the entry has had before.

Plan:
1. Read the same units at a WiNet-S without a proxy, to tell the proxy from the dongle.
2. Ask the units a transport is known to use first: 2 and 3 where 6100 says dongle, 200 over a cable. A slave inverter at unit 2 must still not pass for a pack.
3. A probe lost right after a silent unit is asked once more, after the link is back.
4. Tests with a link that stays silent for 20 s after unit 200.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-20 10:55 CET: built, gate (make check), hassfest and pin-check green. The comparison (.wiki/wiki/sources/silent-unit-proxy-and-dongle-2026-12-20-summary.md): the Modbus proxy holds the link, not the dongle. Setup reads 6100 first, asks for the pack at unit 2 first behind a module, and waits for the inverter after a lost read (subdevice_probe.Prober). Tried at gerd's with the new probe code, read only: pack and wallbox found through the WiNet-S's proxy, both missed before.
Not seen: a setup in a real Home Assistant behind a proxy, with the Connection sensor known. The price: behind a proxy on the cable, a house without a wallbox waits about 40 s for the look for one, about 20 s longer than before. The diagnosis scripts are T-217 (Silent unit in scripts).
<!-- SECTION:NOTES:END -->
