---
id: T-279
title: Device package duplication
status: Ready
assignee: []
created_date: '2026-12-27T11:50:23Z'
updated_date: '2026-12-27T11:52:41Z'
field_updated_at:
  content: '2026-12-27T11:52:41.154Z'
labels:
  - tooling
  - agent
milestone: m-0
dependencies: []
priority: low
ordinal: 159000
workflow_history:
  - at: '2026-12-27T11:50:23Z'
    status: Ready
parent_task_id: T-313
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Fold the repetition the code review found in the device packages into one place each.

Found in the code review of 2026-12-27, T-127 (Code review round). Each needs more than a line, so none was done in the round:
- string_inverter/capability_test.py and ihomemanager/capability_test.py retype register addresses (and the iHomeManager's 32-bit decode and scales) beside their maps, with no test tying them; look them up from the components as the wallbox test's _address does, or one test that each Control.address equals its field's.
- wallbox/capability_test.py and managed_test.py: _follows identical, PLAN_AMPS, DEFAULT_MAX_AMPS, ASKS, ASK_PAUSE, TOLERANCE_A and CHARGING = 3 defined in both (CHARGING again in plausibility.py and as a literal in registers.py); three polling loops in the first and a fourth in the second.
- WallboxPlausibility.from_dict re-implements Plausibility.from_dict.
- _slug identical in string_inverter/document.py and ihomemanager/document.py, inlined in logger/ and micro_inverter/document.py; _meaning identical in three registers.py.
- The 0xAA/0x55 pair under four names in hybrid_inverter (capabilities.MODE_CODES, derived.MODE_ENABLED/MODE_DISABLED, ev_charger.ON/OFF, export_scale.MODE_ON).
- energybridge.async_probe reads a busy dongle's 0x04/0x06 as 'no bridge' where battery/discovery.py excludes SETTLES_NOTHING; both callers treat False and a raise alike, so no behaviour differs today.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-27 CET, from the Library core unit of the same review: four 'holding or input' readers (addresses.read, MappedDevice.async_read_words, diagnosis.word_reader, discovery._read_words, which also unpacks and repacks an Address); the NUL-terminated text decode in model.words_text and TextField.decode; run collapsing in dump._spans and block_test.register_ranges; document_label re-implements slug() without collapsing dashes (check the corpus names first) and copies battery_capacity_high_precision's scale where addresses.declared_field exists; probe labels typed twice in document_probes.py and document_label.py, METER_PROBE naming two different probes; 'ihomemanager' as a literal in discovery.py where every other kind is a constant.
<!-- SECTION:NOTES:END -->
