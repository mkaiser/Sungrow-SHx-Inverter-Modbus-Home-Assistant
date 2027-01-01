---
id: T-366
title: Busy answer in sweep
status: Verify
assignee:
  - '@build-t366'
created_date: '2027-01-01T01:40:13Z'
updated_date: '2027-01-01T09:26:52Z'
field_updated_at:
  status: '2027-01-01T09:26:52.352Z'
  assignee: '2027-01-01T09:06:44.864Z'
  content: '2027-01-01T09:26:52.352Z'
labels:
  - integration
  - agent
milestone: m-0
dependencies: []
priority: medium
ordinal: 215000
workflow_history:
  - at: '2027-01-01T01:40:15Z'
    status: Ready
  - at: '2027-01-01T09:06:44Z'
    from: Ready
    status: WIP
  - at: '2027-01-01T09:26:52Z'
    from: WIP
    status: Verify
requires:
  - "event: a setup through a WiNet-S shared with other clients whose debug log shows a unit busy after its second ask (`units behind the endpoint: ... busy`), and the later look that finds its device"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide what the unit sweep makes of a busy answer (0x04 or 0x06, model.SETTLES_NOTHING), which today decides that a device is not at a unit.

Found in the code review of the library core. model.SETTLES_NOTHING says of 0x04 and 0x06 'a probe retries these and never records them as not there', and the diagnosis's reads do (dump.async_read_retrying). The setup sweep does not:

- prober._ProbedUnit re-raises every exception response at once and notes the unit as answered, so a busy answer gets no second ask (only a lost read does), and the unit counts as there: behind a module the sweep then goes on to the next unit.
- battery.probe_units returns None (no pack) when the type-code read at unit 2 is answered busy. Deliberately: a slave must not be granted a pack on a lost answer, but the pack is then not found either.
- wallbox.probe returns False on any exception response, busy included (wallbox/discovery.py), where energybridge.async_probe raises on SETTLES_NOTHING.

So a WiNet-S that is busy during a first setup (three clients measured at gerd answered about half of the reads 0x04) can leave the entry without its pack or wallbox; subdevice_retry asks again only for a device the entry has had. Not seen at a house; read from the code.

Options:
1. The prober treats a SETTLES_NOTHING answer like a lost read: asked once more after the link is back and RETRY_PAUSE, and a unit that answered only busy is not counted as there (so the sweep does not walk on past 4 on it). The wallbox probe raises on SETTLES_NOTHING like the bridge's. Costs at most one RETRY_PAUSE per busy unit at setup.
2. As 1, and a unit still busy after the second ask is kept as 'busy' in Found.units and asked again by subdevice_retry like a device the entry has had.
3. Leave it: a reconfigure or reload sweeps again; note the gap in the wiki (identify-by-what-answers).

Recommendation: 1, with a test per probe in tests/test_sweep.py and tests/test_prober.py raising the real ServerDeviceBusyError / ServerDeviceFailureError.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2027-01-01 04:47 CET: part of it fixed by the other-devices code review (2ad50e0): wallbox.probe now raises on a busy 0x04/0x06 answer, as the pack and EnergyBridge probes do, and probe_units counts the busy answer as the endpoint answering. Still open: the prober not asking again after a busy answer, and battery.probe_units reporting no pack when unit 2 answers busy.

2027-01-01 09:39 CET: maintainer's decision: option 2. A busy answer (SETTLES_NOTHING) is asked once more after the link is back and RETRY_PAUSE; a unit still busy after that is kept as 'busy' in Found.units and asked again by subdevice_retry like a device the entry has had; a unit that answered only busy does not count as there. The wallbox probe part is done (2ad50e0). Record the rule in doc/architecture.md (discovery) and identify-by-what-answers when built; tests raise the real ServerDeviceBusyError / ServerDeviceFailureError.

2027-01-01 10:27 CET: built (option 2). prober: a busy answer (SETTLES_NOTHING) gets the one more ask per unit after the link and RETRY_PAUSE, also where the unit answered before (a pack's busy type code); a unit busy still is Prober.busy, neither answered nor silent, so the sweep does not walk past it and silent_units never keeps it. sweep: Found.units says 'busy', Found.unsettled names the kinds whose probe a busy answer left open; subdevice_retry looks for those as if the entry had had them (__init__ passes found.unsettled). Tests: test_prober (5, 0x04 and 0x06), test_sweep (4), test_subdevice_retry (1), each failing on HEAD's code. Recorded in doc/architecture.md (discovery) and the wiki (identify-by-what-answers, failed-read-is-not-refusal, log). Not seen at a house: Verify until a setup through a busy WiNet-S shows a unit busy after its second ask and the later look.
<!-- SECTION:NOTES:END -->
