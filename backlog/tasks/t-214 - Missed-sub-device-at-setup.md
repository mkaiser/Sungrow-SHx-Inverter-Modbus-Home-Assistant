---
id: T-214
title: Missed sub-device at setup
status: Done
assignee:
  - '@claude'
created_date: '2026-12-19T22:57:19Z'
updated_date: '2026-12-20T08:33:48Z'
field_updated_at:
  status: '2026-12-20T08:33:48.149Z'
  assignee: '2026-12-20T08:24:04.457Z'
  content: '2026-12-20T08:33:47.266Z'
labels:
  - integration
  - agent
milestone: m-0
dependencies: []
priority: medium
ordinal: 90000
workflow_history:
  - at: '2026-12-19T22:57:20Z'
    status: Ready
  - at: '2026-12-20T08:24:04Z'
    from: Ready
    status: WIP
  - at: '2026-12-20T08:33:48Z'
    from: WIP
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Look again for a battery pack, wallbox or EnergyBridge that did not answer when the entry was set up.

Found in the code review of 2026-12-19: each sub-device is probed once, at setup (`entry_subdevices.py`,
`battery/discovery.py`, `wallbox/discovery.py`). One that misses the probe (busy dongle, outage, an EnergyBridge
while the house islands) is not looked for until the entry reloads: its entities stay unavailable, and without the
pack the `SUNGROW_BATTERY` write bounds are missing.

Plan:
1. Only where the device registry already has that sub-device for this entry and the probe did not find it: probe
   again about every 10 minutes, and schedule one reload when it answers. Never where it was not known before: units
   200 and 2 cost a timeout, and an inverter without an SBR drops the connection on them.
2. Keep the probes on the entry's shared link, one at a time, none while a capability test runs.
3. Stop after the first find, on unload, and when the owner deletes the device.
4. Tests: a known pack missing at setup and answering later reloads once; one never known is never asked again;
   a timeout is not an answer. Then the architecture page's paragraph on sub-devices.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-20 09:33 CET: built. `subdevice_retry.py`: a pack, wallbox or EnergyBridge the device registry knows and setup missed is asked for after 10 min, then twice as long each time up to 6 h, starting with another kind each look; never while a run holds the link; one reload once it answers a full read. Tests: tests/test_subdevice_retry.py. Tried read-only at gerd's: pack found over the cable in 0.2 s, the wallbox through the WiNet-S in 0.1 s when asked first. The reload in a real Home Assistant was not seen on hardware. Found there and filed: T-216 (Silent unit at setup).
<!-- SECTION:NOTES:END -->
