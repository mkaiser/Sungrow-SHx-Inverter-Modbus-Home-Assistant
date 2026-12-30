---
id: T-343
title: Switched-off tests shown
status: Ready
assignee: []
created_date: '2026-12-30T11:21:29Z'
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
