---
id: T-176
title: Site diagnosis button
status: Ready
assignee: []
created_date: '2026-12-12T06:58:56Z'
updated_date: '2026-12-12T06:59:05Z'
labels:
  - integration
  - agent
milestone: m-4
dependencies: []
ordinal: 60000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
One Diagnosis: start on the Site entry that runs the diagnosis, in the chosen mode, on each member inverter in turn, with a Diagnosis view of the Site's tab in the default dashboard.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Asked for by the maintainer on 2026-12-12: one diagnosis button per Site, covering all its inverters.

**What exists.** Each inverter entry has its own diagnosis (buttons, `run_diagnosis` action, the dashboard's Diagnosis view:
`frontend/settings.js`, `run.js`, `tests.js`). A cluster's capability tests already run one at a time: a second start is refused
with `ClusterBusyError` (`cluster_busy`, `custom_components/sungrow_modbus/capability_test.py`). The Site is a config entry of its
own (KIND_SITE, T-057 (Site-wide sensors)), with a device page and a tab of its own in the dashboard (`frontend/tabs.js`).

**The button.** *Diagnosis: start* on the Site device (button and action) runs each member's diagnosis in turn, master first, in the
mode chosen on the Site; the read-only parts (recording) may run on every member at once, the capability tests never. Stop stops
the run and each member's restore completes as now. Another make's inverters on the Site are skipped: nothing of theirs to read.
One document per inverter, as now (results are filed per device); the Site offers each for download, or one archive.

**The dashboard.** The Site's tab gets a Diagnosis view: one run card (mode, Start/Stop, what runs now), then one row per member
with its step, its verdict summary and its download; the questions asked once per run (reporter, consent, leave) are asked once
on the Site and handed to each member. Each inverter's own Diagnosis view stays. `doc/dashboard_diagnosis.md` and
`doc/master_slave.md` say so, with a screenshot on two simulated inverters.

Overlaps T-171 (Device test action), which asks whether the capability action also runs other devices' tests.
<!-- SECTION:PLAN:END -->
