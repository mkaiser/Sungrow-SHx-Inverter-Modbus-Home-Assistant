---
id: T-204
title: Standalone wallbox
status: Hands
assignee: []
created_date: '2026-12-18T22:16:43Z'
labels:
  - wallbox
  - person
milestone: m-4
dependencies: []
priority: medium
ordinal: 84000
requires:
  - "hands: an owner of a wallbox no inverter manages, with a car (devices-wanted row 6)"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
A Sungrow wallbox no inverter manages is tested: its current, start/stop and phases at its own registers, with a car charging (devices-wanted, row 6).

Event: T-003 (Finish wallbox control) and T-020 (Standalone wallbox inference) wait on it.

T-240 (Standalone tests at gerd's) tests gerd's wallbox detached from its inverter and may deliver this event; open is whether a wallbox that was never managed is still needed beside it.
<!-- SECTION:DESCRIPTION:END -->
