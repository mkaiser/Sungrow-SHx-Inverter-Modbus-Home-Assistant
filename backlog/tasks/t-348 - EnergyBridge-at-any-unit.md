---
id: T-348
title: EnergyBridge at any unit
status: Dependency
assignee: []
created_date: '2026-12-30T13:57:05Z'
updated_date: '2026-12-30T14:54:06Z'
field_updated_at:
  status: '2026-12-30T14:42:43.433Z'
  assignee: '2026-12-30T14:42:43.433Z'
  content: '2026-12-30T14:54:06.387Z'
labels:
  - integration
  - agent
milestone: m-0
dependencies:
  - T-349
priority: medium
type: bug
ordinal: 199000
workflow_history:
  - at: '2026-12-30T13:57:06Z'
    status: Ready
  - at: '2026-12-30T14:08:08Z'
    from: Ready
    status: WIP
  - at: '2026-12-30T14:42:43Z'
    from: WIP
    status: Ready
requires:
  - "hands: an EB80T diagnosis"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Find an EnergyBridge at whichever forwarding unit the dongle gives it, not only unit 3, and map the three-phase EB80T (#839).

#839 (apgrieger): SH25T, two SBR192 and an EB80T through a WiNet-S2, whose device list forwards the batteries to 2 and 3 and the bridge (COM1 address 246) to 4. The integration asks only `energybridge.device.UNIT` = 3 (entry_subdevices.py) and the diagnosis only unit 3 (document_probes.meter_unit), so the bridge is never found where a second pack sits at 3. The WiNet-S's mDNS record at that house lists the inverter and both packs, not the bridge, so it cannot say where to look. Only an EB80S has been read (device code 4212, single phase); the EB80T's code and phases B and C are unknown (device-energybridge).

Steps: 1. the diagnosis asks 4127 at each unit from 3 on that no pack or wallbox took, up to the first silent one, and reads the meter window there; 2. the integration does the same, the unit kept with the entry, a silent one asked once (silent_units.py); 3. MODELS and the per-phase fields of the EB80T from its reading (requires an EB80T diagnosis: add it to devices-wanted.md's Most wanted once step 1 is released, since until then the diagnosis does not look past unit 3). Relates to T-187 (EnergyBridge meter device), which covers the EB80S at unit 3.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-30 15:32 CET: steps 1-2 built with T-349 (Dongle unit sweep), uncommitted: the integration finds the bridge at any dongle unit from 3; the diagnosis asks 'unit 4 meter device code' where unit 3 answered (document_probes.METER_PROBES, AFTER_ANSWER; diagnosis.async_probe_siblings), meter_unit returns 3 or 4; no schema bump (an absent label = not asked). Tests in tests/test_diagnosis_api.py and tests/test_sweep.py (setup through a WiNet-S: pack at 2, bridge at 4). Wiki device-energybridge. Open: step 3, the EB80T's code and phases B and C from a reading; add the EB80T to devices-wanted.md's Most wanted once a release carries the unit-4 probe.

2026-12-30 15:54 CET: steps 1-2 committed in bb207b9, not pushed. Waits on T-349 (Dongle unit sweep) and an EB80T diagnosis for step 3.
<!-- SECTION:NOTES:END -->
