---
id: T-382
title: Terminal says worth sending
status: Ready
assignee: []
created_date: '2027-01-01T20:53:14Z'
labels:
  - diagnosis
  - agent
milestone: m-4
dependencies: []
priority: low
ordinal: 222000
workflow_history:
  - at: '2027-01-01T20:53:14Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Let the terminal diagnosis say at the end whether its file is worth sending and why, with the link to the issue form, as the dashboard's red box does.

It prints "send this" after every file (device-diagnosis/scripts/python/diagnosis_devices.py, sungrow_capability_test.py) and names no place to send it. The dashboard's reasons are in DiagnosisRunner.worth_sending (custom_components/sungrow_modbus/diagnosis.py): a control watched work that no release confirms, a firmware nobody sent, a finding, else nothing new. What they weigh is in the library already (hybrid_inverter/seen_firmware.py, capability_test/unlock.py), so the judgement can move there and both call it; the terminal can use only what its pinned wheel has, so it follows a release.
<!-- SECTION:DESCRIPTION:END -->
