---
id: T-149
title: Pack evidence follow-ups
status: Blocked
assignee: []
created_date: '2026-12-01T11:14:00Z'
labels:
  - diagnosis
  - agent
milestone: m-1
dependencies: []
ordinal: 54000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide two edges left by T-137 (Pack probe evidence).

1. Home Assistant's diagnosis documents carry no sibling probes, so since T-137 (Pack probe evidence) they can never say battery-thirdparty: a house with a third-party pack (the maintainer's Pylontech) is named battery-unknown when written from Home Assistant. Option a: the document carries the pack discovery's per-unit states from setup (src/sungrow_modbus/battery/discovery.py's outcome, refused vs no answer, recorded by the entry), so the same rule names it; option b: accept battery-unknown for Home Assistant documents.
2. diagnosis.failure_state counts a gateway's 'target failed to respond' (0x0B, GatewayTargetError) and 'path unavailable' (0x0A) as refusals, so two 0x0B answers from a dongle at units 200 and 2 would now name a file battery-thirdparty. No hardware observation of 0x0B is recorded in the wiki. failure_state decides every capability probe, so changing it globally could turn what a dongle refuses from absent into unknown. Options: a) treat gateway errors as no answer for the pack probes only; b) globally; c) leave until a diagnosis shows 0x0B.
<!-- SECTION:DESCRIPTION:END -->
