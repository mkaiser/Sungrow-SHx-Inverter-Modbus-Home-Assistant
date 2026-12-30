---
id: T-176
title: Site diagnosis button
status: Verify
assignee:
  - '@claude'
created_date: '2026-12-12T06:58:56Z'
updated_date: '2026-12-13T07:43:21Z'
labels:
  - integration
  - agent
milestone: m-4
priority: medium
ordinal: 60000
dependencies:
  - T-206
requires:
  - "hands: Start all on a real master-and-slave cluster, read-only first, then extended"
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

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-12: built (custom_components/sungrow_modbus/site_diagnosis.py). The Site device has Diagnosis: mode, start, stop and current step; start hands the run to each member's runner: read-only all at once, extended one after another master first, auto repeat on for each. Every member is checked (questions, capability_test permission) before the first starts. Dashboard: the Site's group has a Diagnosis tab (layout revision 12): Start all / Stop all, the Site's step, and per inverter its step, result and last finished, a tap opening that inverter's own Diagnosis, where its download is. The Site's own entities now win over the master's in the Site's family (sungrow-modbus.js). tests/test_site_diagnosis.py, tests/test_dashboard_strategy.py. Docs: dashboard_diagnosis.md, master_slave.md, dashboard.md, architecture.md.
Left from the plan: no Site action (the buttons only; T-171 (Device test action) decides on actions); the questions stay each member's, not asked once on the Site; no screenshot yet (needs two simulated inverters as a cluster).

2026-12-12: committed 06bb760, released in 0.1.72. Next: the screenshot of the Site's Diagnosis tab on two simulated inverters as a cluster, for doc/dashboard_diagnosis.md; then Verify on a real cluster.

2026-12-13 08:45 CET: the screenshot of the Site's Diagnosis tab, on two simulated inverters as a cluster, is in doc/dashboard_diagnosis.md (doc/images/HA-dashboard-site-diagnosis.png, shot dashboard-site-diagnosis in scripts/dev/screenshot.py). Left: Start all on a real cluster (read-only first, then extended), so Verify.
<!-- SECTION:NOTES:END -->
