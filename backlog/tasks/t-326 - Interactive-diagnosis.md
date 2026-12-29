---
id: T-326
title: Interactive diagnosis
status: Verify
assignee: []
created_date: '2026-12-28T13:57:21Z'
updated_date: '2026-12-29T08:49:50Z'
field_updated_at:
  status: '2026-12-28T14:48:16.360Z'
  labels: '2026-12-28T14:02:56.745Z'
  content: '2026-12-29T08:49:50.313Z'
labels:
  - diagnosis
  - agent
milestone: m-0
dependencies: []
priority: medium
ordinal: 181000
workflow_history:
  - at: '2026-12-28T13:57:21Z'
    status: Ready
  - at: '2026-12-28T14:48:16Z'
    from: Ready
    status: Verify
requires:
  - "hands: an iHomeManager owner (#815) and an SG owner with a meter (devices-wanted item 15) each run their interactive diagnosis step once from a release that has it"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Build an interactive diagnosis on the diagnosis dashboard (named "Guided steps" until the maintainer renamed it): the owner does one thing in the app or at the device, the integration watches the registers it should move and records before and after in the diagnosis document.

Decided by the maintainer (2026-12-28): a generic guided step, not a passive record. Read only: no leave, no snapshot, no restore.

Shape:
- Library: a catalogue of steps, each with an instruction (translated), the registers it watches, when it applies (device kind, firmware, car plugged or not), an optional value the owner types (what they set in the app), and a time limit (about 10 min, for the cloud's delay).
- Dashboard: a card listing the steps still wanted for this device; Start shows the instruction, polls the watched registers faster, shows each change live, and writes the result into the diagnosis document. Start from the question area in `custom_components/sungrow_modbus/frontend/run.js` (_ask).
- Wanted list: an item names its step instead of a page of instructions.

First steps:
1. iHomeManager feed-in limit (#815): the owner changes the limit in iSolarCloud (e.g. 60 -> 70 %) and types their PV size in kWp; watch 8028, 8029, 8031. 8029 moving to the new ratio times the kWp = derived; not moving = a setting of its own; 8028 moving or not = whether it reports the app's switch. Evidence so far: wiki device-ihomemanager (8029 at 7.3, 4.9 and 15.0 kW, beside 60 %, 0 % and 0 %; the #815 owner's 12.22 kWp times 60 % is 7.33 kW, so derived is likely). The kWp is in no documented iHomeManager or hybrid register (only the SG's holding 5016), so the step asks for it. 8029 is not in V1.0.2, so never written.
2. SG export limit (devices-wanted item 15): the owner sets a limit and types its value; watch 5011 and 5015 for the scale.
Later: wallbox disabled in the app, car plugged and not (item 12, 21312); 13087 under an iHomeManager (#817).

Not in this task: whether the app's limit holds while 8028 reads off; that needs export (summer) and stays with T-120 (iHomeManager capability test).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-28 15:03 CET (save): task created and decided (generic guided step), not started. Next: design the step catalogue in the library, then the dashboard card from frontend/run.js's question area; first steps #815 (8028/8029/8031) and devices-wanted item 15. #815 reply drafted in tmp/replies.md (unposted). Uncommitted: this task, T-120 (iHomeManager capability test)'s note, wiki device-ihomemanager + log.md.

2026-12-28 15:05 CET: maintainer asked whether a guided dashboard step could be reused. Candidates of the same shape (owner acts in the app or at the device, the diagnosis reads before and after): devices-wanted item 15 (SG export limit set in the app, typed value vs 5011 = the scale), item 12 (wallbox disabled in the app, car plugged and not: 21312), #815 here (8028/8029/8031), #817 (13087 switching itself off under an iHomeManager). A typed value is what passive recording cannot give. Existing UI to build on: the question area in frontend/run.js (_ask). Undecided: generic guided step vs passive record.

2026-12-28 15:13 CET: #815 owner's array is 12.22 kWp; 60 % of it = 7.33 kW = 8029's 7.3. Wiki device-ihomemanager, its sixth source page and log.md updated; #815 reply in tmp/replies.md redrafted (no kWp question).

2026-12-28 15:20 CET: plan made (read only). Library src/sungrow_modbus/guided_steps.py + per-device tables (ihomemanager/, string_inverter/), Watch(component, field) not addresses; step 2 needs a read-only SgExportLimit (5010, 5011, 5015 holding) left out of COMPONENTS. Runner in custom_components/sungrow_modbus/guided_steps.py on runtime_data.guided_step, 10 s polls via device.async_read_words, no polling pause, refused while a write owner or diagnosis runs; Store kept per firmware (kept_firmware); attached like recording.async_attach, serial-guarded. Websocket list/start/finish/cancel/subscribe; card frontend/steps.js, texts in shared.js TEXT, layout.json diagnosis Run section. Maintainer decided: schema bump to 35; raw readings plus a verdict; every run kept, Run again allowed. Typed value: in the step's result (`typed`), with reference.md's "only user_inputs came from a person" rule amended for it (maintainer, option B).

2026-12-28 15:48 CET: built. Library src/sungrow_modbus/guided_steps.py with ihomemanager/ and string_inverter/guided_steps.py (watches by component and field, labels, verdict names, judges), SgExportLimit (holding 5010/5011/5015, out of COMPONENTS), addresses.register_number. Runner custom_components/sungrow_modbus/guided_steps.py (10 s reads, gap/refused, contention back-off, ends done/time/cancelled/restart/lost; Store per firmware, every run kept up to 50; removed with the entry), attached to the document beside the recording and in diagnostics. Document SCHEMA 35, reference.md amended (typed beside the readings). Websocket guided_steps, /subscribe, /start, /end (admin). Card frontend/steps.js in the Run -> Start group (layout revision 22, module 12), shows nothing on a hybrid. Docs: architecture.md, dashboard_diagnosis.md, devices-wanted item 15, ingest skill step 7; wiki concepts/guided-steps. Tests: test_guided_steps.py, test_guided_steps_entry.py, strategy test. Verify: run each step once on a real SG and iHomeManager (the card in a browser, the document's guided_steps), and the card's look (no screenshot yet).

2026-12-28 15:49 CET (save): built and in Verify; all uncommitted. Running: make check > /tmp/check3.log (first full run stopped at backlog-check, fixed: requires hands, SUMMARY rendered). Next: if green, python3 .agents/tools/commit.py -F /tmp/t326-msg.txt -- this task's files (src/sungrow_modbus/guided_steps.py, ihomemanager/ and string_inverter/guided_steps.py, string_inverter/registers.py, addresses.py, diagnosis_document.py; custom_components guided_steps.py, __init__.py, coordinator.py, entry_kinds.py, diagnosis.py, device_diagnosis.py, diagnostics.py, websocket.py, frontend/steps.js, shared.js, sungrow-modbus.js, layout.json; tests test_guided_steps*.py, test_dashboard_layout.py, test_dashboard_strategy.py; doc/architecture.md, doc/dashboard_diagnosis.md, device-diagnosis/reference.md, devices-wanted.md, .agents/skills/ingest-diagnoses/SKILL.md; wiki concepts/guided-steps.md, index.md, log.md, device-ihomemanager, device-sg-rt, the p023 port503 source page; this task, backlog/SUMMARY.md). Not t-084 (another session's). Card drawn headless with a stand-in hass (/tmp/stepsshot/*.png), looks right; gaps text reworded after. #815 reply redrafted in tmp/replies.md, unposted.

2026-12-28 15:57 CET: gate green (15419 passed). Committed: 4374102 carries only src/sungrow_modbus/guided_steps.py (a diagnostic re-run of commit.py with one path committed it under the full message); the next commit carries the rest. Verify: each step once on a real iHomeManager and SG.

2026-12-28 16:21 CET (save): committed (4374102, 54afd67), unpushed. Shown on the simulator: scratch HA on :8127 (/home/vscode/sungrow-scratch, dev/dev, started by SUNGROW_DEV_CONFIG=../../home/vscode/sungrow-scratch SUNGROW_DEV_PORT=8127 scripts/dev/develop.sh, log /tmp/scratch-ha.log) with an iHomeManager entry on make sim-ihm-bg (:5021); the step ran end to end in the browser (/tmp/stepsdemo/demo.py, screenshots there), app change played by writing 8029/8031 into the simulator. Both still running; asked the maintainer whether to stop them. The SG seed lacks 5010-5015, so its step cannot be shown on the simulator.

2026-12-28 16:38 CET: renamed by the maintainer to Interactive diagnosis (Interaktive Diagnose), everywhere: modules interactive_diagnosis.py, InteractiveDiagnosisRunner, runtime_data.interactive_diagnosis, websocket sungrow_modbus/interactive_diagnosis*, document key interactive_diagnosis (schema 35, unreleased), store sungrow_modbus.interactive_diagnosis.<entry_id>, card frontend/interactive.js (layout type interactive), wiki concepts/interactive-diagnosis. Gate green (15433 passed).

2026-12-28 16:48 CET (save): this task's commits squashed into 97767d9 (unpushed); scratch HA :8127 and sim-ihm still running.

2026-12-29 09:50 CET: released in 1.0.12, so an owner can run the steps now; the draft for #815 is in tmp/replies.md for the maintainer to post.
<!-- SECTION:NOTES:END -->
