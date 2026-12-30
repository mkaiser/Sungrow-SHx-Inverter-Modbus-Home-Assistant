---
id: T-343
title: Switched-off tests shown
status: Verify
assignee:
  - '@claude-beta-session'
created_date: '2026-12-30T11:21:29Z'
updated_date: '2026-12-30T14:38:06Z'
field_updated_at:
  status: '2026-12-30T11:43:08.270Z'
  assignee: '2026-12-30T11:23:42.371Z'
  content: '2026-12-30T14:38:06.314Z'
labels:
  - diagnosis
  - agent
milestone: m-0
dependencies: []
priority: medium
ordinal: 194000
workflow_history:
  - at: '2026-12-30T11:21:29Z'
    status: Ready
  - at: '2026-12-30T11:23:42Z'
    from: Ready
    status: WIP
  - at: '2026-12-30T11:43:08Z'
    from: WIP
    status: Verify
requires:
  - "hands: on a beta with this change, the Diagnosis tab shows the switched-off box at the top, its link scrolls to Allowed tests, and an extended run with the clock off names it in the finished notice"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Make the capability test's switched-off and experimental steps visible on the dashboard's Diagnosis tab, and show when a run started.

Found 2026-12-30 at bar12: an extended run left the clock as "readable", because its step is off by default, and nothing said so; the maintainer did not know when a run he had left for days had started.

What the maintainer asked for:
1. **Switched-off steps are said, with the way to switch them on.** `features.py` reports a step that was not allowed as "readable: its registers answered; nothing wrote to them", the same words as a step with nothing to write; `DiagnosisRunner.awaiting_test()` drops the clock while its switch is off, so the tab does not list it either. When a step was switched off for the run, the result says so (document, finished notification, tab), naming *Allowed tests*.
2. **Disabled and experimental tests prominent on the Diagnosis tab.** The tests card lists every step the run did not do because it is switched off, near the top, with a link that unlocks and scrolls to the *Allowed tests* group (the settings card already scrolls to a field for the installation questions, `SHOW_ANSWERS` in frontend/settings.js).
3. **The clock switch is marked experimental**: a step that has been watched on few firmwares (the clock: P020 only) carries an *experimental* label in *Allowed tests* and in Configure, in both languages, so an owner sees it was hardly done before. Decide whether the label follows from data (no release confirms the control on this firmware, `confirmed_on_firmware`) or is set per step.
4. **A run that did not have every step allowed says so somewhere visible**: the tab and the finished notification name the steps that were off (the experimental ones included), and the document already carries the permissions (`permissions(self.entry.options)` in custom_components/sungrow_modbus/diagnosis.py).
5. **When the run started**: the tab, and the progress or step sensor's attributes, show the start time of the current or last run, for runs continuous mode starts too (the Start button's state holds only the last press).
6. **Docs name the dashboard path first**: device-diagnosis/devices-wanted.md item 22 and lines on *Configure* (133, 223), doc/capability_tests.md's clock row, doc/dashboard_diagnosis.md section 3; *Configure* as the alternative.

Tests: a run with the clock switched off reports it as switched off, not readable alone; the tab view (websocket `diagnosis` view) lists the steps off and the start time; texts in en and de (generated files through scripts/generate/descriptions.py, never by hand).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-30 12:36 CET: implemented, gate running. Library: a run records the permissions it lacked (conditions.not_allowed, engine.not_allowed/PERMISSIONS); features.SWITCHED_OFF for a set whose only check had no leave (ALLOWED_BY; export limiting left out, it runs where limitation is on), also on a simulator; summary line features_switched_off. Integration: diagnosis_settings.switched_off/step_of/label/EXPERIMENTAL (clock and the wallbox's writes, decided per step: a static label in Configure cannot follow data); the results view carries switched_off, settings_step, started, continuous_since; the finished notice of an extended run names the switches off (notice_switched_off), labels loaded before the callback; diagnosis_finished has attribute started, the status sensor continuous_since. Frontend: tests.js box at the top with the list and a link that scrolls to Allowed tests (SHOW_TESTS); it does not unlock, the hold stays the guard. Labels 'Experimental: ...' in en/de. Docs: devices-wanted 22, capability_tests, dashboard_diagnosis, integration_options, integration_help; lines 133/223 of devices-wanted stay on Configure, since the iHM's and SG's tests are not in the dashboard's Allowed tests. Gap: SG start/stop and iHM charger, off by default too, have no dashboard switches.

2026-12-30 12:42 CET: make check green (15781 passed, 1 skipped). Verify on a real dashboard with the next beta.

2026-12-30 13:35 CET: after bar12's screenshot, the maintainer's changes: the worth-sending box first on the tests card, red when worth sending, one bullet a reason and one a control it unlocks, the German rewritten (box and notice, no 'wirken sehen'); awaiting_test leaves out what the kept runs confirmed (the clock was called hidden beside its unlock). Release 1.0.13b2 stopped for it, tag deleted unpushed; gate rerunning.

2026-12-30 14:40 CET: released as 1.0.13b2 (pushed at the maintainer's go, PyPI approved, GitHub pre-release); installed at bar12 and gerd by update.install v1.0.13b2, config valid, restarting; the maintainer reruns the clock test at bar12 on it.

2026-12-30 15:20 CET: the maintainer's next round, uncommitted: the hidden-controls note as a box with one bullet a control and a link to Allowed tests, German 'fortlaufend' renamed 'kontinuierlich' (layout revision 23), the unlock sentence rephrased. Screenshots on the scratch instance (:8127) found the links in both boxes rendered as the page URL (el() given an element as text), also in the published 1.0.13b2: fixed in the tree. Goes out as 1.0.13b3. Commit only these lines: T-345 (Managed test via dongle) edits the same text table.

2026-12-30 16:00 CET: committed the round: hidden controls as a box with bullets and a link to Allowed tests, the switched-off heading 'wird übersprungen', German 'kontinuierlich' (layout revision 23), the unlock sentence 'Wenn du uns diese Diagnosedaten schickst ...', and the fix for both links rendering as the page URL (also in the published 1.0.13b2). Gated on 34d7f77 in a temp worktree: green but for one test that fails on HEAD's T-345 (Managed test via dongle) task file. Next: the release session ships it as 1.0.13b3; Verify stays open for the hands check.
<!-- SECTION:NOTES:END -->
