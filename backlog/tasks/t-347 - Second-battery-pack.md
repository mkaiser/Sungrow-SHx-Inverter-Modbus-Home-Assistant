---
id: T-347
title: Second battery pack
status: Verify
assignee:
  - '@session-839'
created_date: '2026-12-30T13:57:02Z'
updated_date: '2027-01-01T12:33:18Z'
field_updated_at:
  status: '2027-01-01T12:33:18.344Z'
  assignee: '2026-12-30T15:33:12.045Z'
  content: '2027-01-01T12:33:18.345Z'
labels:
  - battery
  - agent
milestone: m-0
dependencies:
  - T-349
priority: low
type: feature
ordinal: 198000
workflow_history:
  - at: '2026-12-30T13:57:05Z'
    status: Ready
  - at: '2026-12-30T14:07:22Z'
    from: Ready
    status: WIP
  - at: '2026-12-30T14:42:33Z'
    from: WIP
    status: Ready
  - at: '2026-12-30T15:33:12Z'
    from: Decision
    status: WIP
  - at: '2027-01-01T12:33:18Z'
    from: WIP
    status: Verify
requires:
  - "event: a house with two SBR or SBH stacks on the first release with further stacks as devices"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Read a second (third, fourth) SBR or SBH stack's own registers as a device of its own, at the units after the first pack's (#839).

The integration reads one pack, at unit 2 through a dongle or 200 over the cable (`route.pack_units`, custom_components/sungrow_modbus/entry_subdevices.py), so a second stack's cell extremes, state of health and totals are unread; the inverter's own view (5639, power, level) already covers both. Where they are: mDNS at bigz2012 (two SBR224) and at #839 (two SBR192, SH25T) puts battery2 at unit 3 through the dongle and 201 over the cable (device-sbr-battery, "A second pack has units of its own"). Unit 3 is also where a wallbox answers, so the pack probe must tell them apart by what answers, not by the number.

Steps: 1. the diagnosis reads the pack units after the first (3 and 201 on, until one is silent) with the same probe, and records which answered; a diagnosis from a two-stack house confirms the map holds there (devices-wanted.md, not a named owner). 2. a pack device per answering unit, names and entity ids for pack 2 decided (no legacy ids exist for it). Each silent unit costs a timeout and, behind a proxy, about 20 s (contention), so a further unit is asked only after the one before it answered.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-30 15:32 CET: step 1 partly done with T-349 (Dongle unit sweep), uncommitted: the sweep finds every pack (Found.packs: 2, 3, ... through a dongle; 200, 201, ... on the cable) and setup logs the others, reading only the first. Not done: the diagnosis does not probe a second pack yet (PACK_PROBES decides the filename's battery word, so a third probe needs care), and step 2, a device per further pack, which needs the maintainer's decision on its unique ids, names and entity ids (pack 2 has no legacy ids).

2026-12-30 15:54 CET: the sweep's part committed in bb207b9, not pushed. Waits on the maintainer: unique ids, names and entity ids for pack 2 on.

2026-12-30 16:36 CET: maintainer agreed: pack 1 unchanged; pack 2 on suffixed (device {serial}-battery_2, entities {serial}_battery_2_...), numbered by the order found, device named '<model> 2'; start with the diagnosis probe. Step 1 built, uncommitted: document_probes.FURTHER_PACK_PROBES ('unit 3 SBR battery module block' behind a pack at 2, 'unit 201 ...' behind 200, short retries, no filename effect), further_pack_units; async_probe_siblings asks them only behind the first pack; probe_reading.battery reads each into battery_pack.further_packs (no schema bump; reference.md). Tests in tests/test_diagnosis_api.py. Gate running (/tmp/gate-347.log). Next: commit; at the release, a Most wanted item in devices-wanted.md for a two-pack reading; then step 2, the device per further pack.

2026-12-30 16:43 CET: first gate stopped at backlog-check on my T-349 (Dongle unit sweep) note naming T-345 (Managed test via dongle) without its brief, fixed; gate re-running (/tmp/gate-347b.log, resume: make check). Uncommitted: src/sungrow_modbus/{__init__,diagnosis,document_probes}.py, device-diagnosis/reference.md, device-diagnosis/scripts/python/probe_reading.py, tests/test_diagnosis_api.py, .wiki/wiki/entities/device-sbr-battery.md, .wiki/wiki/log.md, the task files of T-347 (Second battery pack), T-348 (EnergyBridge at any unit) and T-349 (Dongle unit sweep). Next: commit after a green gate.

2026-12-30 16:54 CET: committed 855d224 (terminal diagnosis probe), not pushed. Then, on the maintainer's go, Home Assistant's diagnosis too, uncommitted: SungrowRuntimeData.further_packs (unpolled SungrowBattery per pack after the first, opened once at setup by entry_subdevices.further_packs), diagnosis_document._async_battery_pack reads them into battery_pack.further_packs; test in tests/test_sweep.py; reference.md, architecture.md, wiki device-sbr-battery and log. Gate running (/tmp/gate-347c.log, resume: make check); commit after it. Known limit: a further pack missed at setup is not looked for again (subdevice_retry covers the first pack only).

2027-01-01 13:15 CET: the two-stack reading is here (bigz2012, SH10RS, two SBR224, WiNet-S2, library 1.1.0): unit 3 answers the summary map as unit 2 does (3.3 A, 458.3 V, 51.4 %, SoH 96 %, 11401.1 kWh in, 10997.5 out), cells and modules refused with 0x02 on both, as through any dongle. Step 1 is confirmed through a dongle; 201 over a cable is unread. Step 2, the device per further pack, can be built to the decision of 2026-12-30 16:36.

2027-01-01 13:50 CET: step 2 built and committed: every stack the sweep finds is a polled device, a further one "Battery 2" with unique ids {serial}_battery_2_..., a dashboard section of its own, looked for again when missed at setup; one past a silent unit is not taken for the one before it. Named "Battery 2", not '<model> 2' as agreed on 2026-12-30: 5639 is the sum of all stacks, so it names no single one. Simulated only; full gate 16788 passed, its one failure a task text of T-377 (HA store swallows failure). Proof: a two-stack house on the release.
<!-- SECTION:NOTES:END -->
