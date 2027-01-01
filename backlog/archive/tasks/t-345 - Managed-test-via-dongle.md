---
id: T-345
title: Managed test via dongle
status: Done
assignee: []
created_date: '2026-12-30T13:28:52Z'
updated_date: '2027-01-01T21:32:19Z'
field_updated_at:
  status: '2027-01-01T21:32:19.425Z'
  assignee: '2026-12-30T14:17:43.051Z'
  content: '2027-01-01T21:32:19.425Z'
labels:
  - wallbox
  - agent
  - firmware
milestone: m-0
dependencies: []
priority: medium
ordinal: 196000
workflow_history:
  - at: '2026-12-30T13:28:52Z'
    status: Ready
  - at: '2026-12-30T13:29:10Z'
    from: Ready
    status: WIP
  - at: '2026-12-30T14:17:43Z'
    from: WIP
    status: Verify
  - at: '2027-01-01T21:32:19Z'
    from: Verify
    status: Done
requires:
  - "event: a managed wallbox test run from an inverter entry with a car charging, on a release that has it"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Let an inverter entry that reads its wallbox behind its own WiNet-S run the managed wallbox test (sungrow_modbus.wallbox.managed_test) itself, opted in by the experimental switch Wallbox test under its Allowed tests. Today only a wallbox entry of its own can start it (wallbox_capability_test.consented and managing_entry), so an AC011E-01 with no Modbus at its own address (discussion #828, josch88: 502, 516 and 443 refused, SH10RT on P023) cannot be tested, although the test writes only the inverter at unit 1 and only reads the wallbox, both through the dongle the entry already uses. A passed run is the evidence for adding P023 to CONFIRMED_ON_FIRMWARE[EV_CHARGER_CONTROL] by hand: unlock.CONFIRMS has no wallbox check, so nothing unlocks on the device by itself.

Meanwhile device-diagnosis/scripts/python/sungrow_managed_wallbox_test.py runs the same test through the WiNet-S from a PC (Home Assistant's entry disabled during it).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
1. diagnosis_settings.parts(): an inverter entry whose runtime.wallbox is set (read behind its dongle, not is_wallbox_only) gets CONF_CAPABILITY_TEST_WALLBOX in TESTS, the same key and default (off) as the wallbox entry's, already in EXPERIMENTAL; with CONF_WALLBOX_MAX_AMPS. Not CONF_WALLBOX_STANDALONE: behind the dongle means managed. switched_off() then lists it, so the box from T-343 (Switched-off tests shown) names it. Configure shows the same option (one answer per question).
2. wallbox_capability_test: consented() accepts such an inverter entry; managing_entry() returns the entry itself there; check_options() gives it managed and start/stop only, never the standalone checks. Rewrite consented()'s docstring: the dongle-sessions reason does not hold for a test on the entry's own session that writes only the inverter.
3. WallboxTestRunner._async_run_managed: when the managing entry is the entry itself, pause it once and pass async_test_owns_writes the entry once (pauses nest, coordinator.async_paused).
4. DiagnosisRunner: the wallbox part (PART_WALLBOX) after an extended run, auto repeat and wallbox_due already reach runtime_data.wallbox; check they run on an inverter entry with the switch on and a car charging, and that the managed block reaches the diagnostics download beside the inverter firmware.
5. Leftover: entry_kinds.py's snapshot check at setup and the Repairs issue (async_raise_wallbox) run for inverter entries too; async_restore_leftover holds that entry once.
6. Texts: the switch's label and description for the inverter's options page (init step) through scripts/generate/tables and descriptions.py, en and de; doc/integration_options.md; device-diagnosis/devices-wanted.md names the dashboard switch for an SH-RT with a wallbox behind its WiNet-S.
7. Tests on the pattern of tests/test_wallbox_pairing.py: the switch shown only with a dongle wallbox; leave off writes nothing; a managed run from the inverter entry writes only unit 1 and keeps its ledger; a leftover snapshot on an inverter entry is restored before the next run; no standalone check is offered.
8. Wiki device-wallbox (Two ways in / the managed test row), log.md; make check.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-30 14:42 CET: implemented, uncommitted: diagnosis_settings.tests_dongle_wallbox + parts() (switch and cap in the inverter's Allowed tests), wallbox_capability_test (consented, managing_entry returns the entry itself, check_options managed+start/stop only, _distinct for pause/write hold), diagnosis.py (wallbox part after part B when wallbox_due), __init__.py (leftover repair at setup via entry_kinds.async_check_wallbox_capability_test), options flow init section (switch + optional cap), strings.json + german_texts.json + make gen, doc/integration_options.md, doc/architecture.md, devices-wanted.md row 23, wiki device-wallbox + log. Tests: tests/test_wallbox_dongle_managed_ha.py (6 pass); test_wallbox_capability_test_ha.py's dongle test rewritten. Next: the wallbox/options test subset (running), then make check, commit.

2026-12-30 14:45 CET: two pinned tests updated (test_wallbox_one_device: the switch and cap offered, no wallbox address/standalone/managed-by; test_wallbox_capability_test_ha: a leave stored before minor 3 is dropped by migration and writes nothing). Running: make check (log /tmp/t345-check.log, started 14:44). Next: read its exit code, then commit on the maintainer's go: the changed files (git status), as AGENTS.workflow.md, *Git*, says. Uncommitted: custom_components/sungrow_modbus/{__init__,diagnosis,diagnosis_settings,entry_kinds,options_flow,options_flow_page,options_flow_devices,wallbox_capability_test}.py, strings.json, translations/{en,de}.json, scripts/generate/tables/german_texts.json, doc/{integration_options,architecture,text_translation_review}.md, device-diagnosis/devices-wanted.md, .wiki/wiki/entities/device-wallbox.md, .wiki/wiki/log.md, tests/test_wallbox_dongle_managed_ha.py, tests/test_wallbox_capability_test_ha.py, tests/test_wallbox_one_device.py, this task. Owed: the #828 reply in tmp/replies.md.

2026-12-30 15:03 CET: shared-tree make check: 15795 passed, 1 failed (test_dashboard_layout revision: another session's uncommitted layout.json/German rename, not this task). Running: isolated gate in worktree /tmp/t345wt (HEAD + T-345 (Managed test via dongle) only, make gen then make check; log /tmp/t345wt-check.log). Next: on green, commit with commit.py; german_texts.json, translations/de.json, doc/text_translation_review.md via --blob from /tmp/t345wt (the other session edits them); then git worktree remove /tmp/t345wt. Owed: the other session's fortlaufend->kontinuierlich rename must catch the new init capability_test_wallbox German text; the #828 reply.

2026-12-30 15:17 CET: gate green in isolation (a worktree of HEAD plus this task's change only: make check exit 0, 15796 passed); committed. Verify: an inverter entry with a wallbox behind its WiNet-S and a car charging runs the managed test from Home Assistant after the next release; a passed run on P023 adds it to CONFIRMED_ON_FIRMWARE[EV_CHARGER_CONTROL] by hand. Owed: the other session's German rename (fortlaufend -> kontinuierlich) must include options.step.init...capability_test_wallbox.

2026-12-30 23:35 CET: the #828 reply drafted in tmp/replies.md (the test at the inverter after the next release; the file to the maintainer, who adds P023). Investigated whether an AC011E-01 can be an entry of its own: no Modbus over its WLAN by evcc's reports, only RTU on RS485 at 248 (via WiNet-S or a gateway taken from the inverter); ingested as the wiki source ac011e-01-own-address-2026-12-30, the wallbox page updated. Open: whether a newer AC011E-01 firmware opens 516 (the owner's wallbox firmware not reported).

2027-01-01 22:32 CET (T-061 (Ingest new diagnoses)): passed at Josch's (#828) on 1.1.0: an SH6.0RT-V112 on P023, an AC011E-01 behind its WiNet-S, a car charging, run from the inverter's entry, code 0, all three checks. P023 is in CONFIRMED_ON_FIRMWARE[EV_CHARGER_CONTROL], held by tests/test_pv_generation_cut.py (WATCHED_BY_THE_CAR).
<!-- SECTION:NOTES:END -->
