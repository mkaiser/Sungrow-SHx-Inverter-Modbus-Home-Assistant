---
id: T-247
title: Screenshots without preview
status: Ready
assignee: []
created_date: '2026-12-22T11:39:41Z'
updated_date: '2026-12-22T14:22:59Z'
field_updated_at:
  content: '2026-12-22T14:22:59.110Z'
labels:
  - docs
  - agent
milestone: m-3
dependencies: []
priority: low
ordinal: 110000
workflow_history:
  - at: '2026-12-22T11:40:02Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Retake the screenshots that show the preview: the Add integration search (doc/images/HACS-add-integration-sungrow-modbus.png, shown in doc/installing.md and device-diagnosis/README.md) and Add from link (doc/images/HA-marketplace-add-from-link.png, the preview channel's address); then check every other image in doc/images/ for "(preview)" or the -preview repository, and update the alt texts.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-22 15:25 CET: retook both with screenshot.py's new shots add-integration (scratch HA) and marketplace-add-from-link (make marketplace): 'Sungrow Modbus' and the main repository's link, no preview. Alt texts in doc/installing.md and device-diagnosis/README.md fixed; installing.md's table now shows the dialog's one field, GitHub link (the Type row is gone from the dialog). hacs_testbed.sh points at the main repository; the preview stays only for T-052 (Preview users handover)'s handover check, under a REMOVE-WHEN. Done.
<!-- SECTION:NOTES:END -->
