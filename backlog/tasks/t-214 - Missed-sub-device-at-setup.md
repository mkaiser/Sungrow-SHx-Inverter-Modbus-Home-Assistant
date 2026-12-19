---
id: T-214
title: Missed sub-device at setup
status: Ready
assignee: []
created_date: '2026-12-19T22:57:19Z'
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
