---
id: T-149
title: Pack evidence follow-ups
status: Done
assignee: []
created_date: '2026-12-01T11:14:00Z'
updated_date: '2026-12-01T17:08:00Z'
labels:
  - diagnosis
  - agent-live
milestone: m-0
dependencies: []
ordinal: 54000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide two edges left by T-137 (Pack probe evidence).

1. Home Assistant's diagnosis documents carry no sibling probes, so since T-137 (Pack probe evidence) they can never say battery-thirdparty: a house with a third-party pack (the maintainer's Pylontech) is named battery-unknown when written from Home Assistant. Option a: the document carries the pack discovery's per-unit states from setup (src/sungrow_modbus/battery/discovery.py's outcome, refused vs no answer, recorded by the entry), so the same rule names it; option b: accept battery-unknown for Home Assistant documents.
2. diagnosis.failure_state counts a gateway's 'target failed to respond' (0x0B, GatewayTargetError) and 'path unavailable' (0x0A) as refusals, so two 0x0B answers from a dongle at units 200 and 2 would now name a file battery-thirdparty. No hardware observation of 0x0B is recorded in the wiki. failure_state decides every capability probe, so changing it globally could turn what a dongle refuses from absent into unknown. Options: a) treat gateway errors as no answer for the pack probes only; b) globally; c) leave until a diagnosis shows 0x0B.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-01 16:53 CET: decided by the maintainer: 1a, 2c. (1a) battery.search_units keeps what units 200 and 2 answered at setup (PackSearch; probe_units is its unit alone, for the capability test's pinned wheel); runtime_data.battery_search holds it; the integration's document publishes it under the pack-probe labels (diagnosis.pack_probe_states: failure_state for an exception, present for a plausible answer, unavailable for 0/0xFFFF, nothing for a unit not asked), so no_sungrow_pack decides both producers alike. DEVICE_TYPE_PROBES names the unit-2 device type label once. Tests: test_battery_discovery, test_gui_diagnosis_document. (2c) gateway exceptions stay refusals; note in the wiki's failed-read-is-not-refusal. Live check left: a Home Assistant diagnosis at the maintainer's SH10RT (direct LAN, Pylontech) shows refused or no answer at units 200 and 2; refused at both names it battery-thirdparty, otherwise battery-unknown stays correct.

2026-12-01 18:08 CET: live check at the maintainer's SH10RT (read-only, .wiki/raw/mkaiser-pack-units-2026-12-01.md): without an SBR it drops the TCP connection at units 200 and 2 (0.2-0.5 s, two of two each, unit 1 fine before and after) instead of refusing, so battery-thirdparty was unreachable there. Decided by the maintainer: B, battery-thirdparty is no longer a filename word (_battery_word: battery registers without a Sungrow pack are battery-unknown; no_sungrow_pack deleted), and 1a's code (search_units, battery_search, pack_probe_states) removed again as purposeless. devices-wanted counts third-party packs from the owner's answer (generate_devices_wanted.third_party_said). Wiki: source page, failed-read-is-not-refusal, installation-mkaiser.
<!-- SECTION:NOTES:END -->
