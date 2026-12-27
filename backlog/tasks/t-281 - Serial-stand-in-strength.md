---
id: T-281
title: Serial stand-in strength
status: Decision
assignee: []
created_date: '2026-12-27T11:52:38Z'
labels:
  - diagnosis
  - agent
  - privacy
milestone: m-1
dependencies: []
priority: medium
ordinal: 137000
workflow_history:
  - at: '2026-12-27T11:52:38Z'
    status: Ready
parent_task_id: T-313
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide whether the serial stand-in's reversibility is accepted or the stand-in is shortened.

document_privacy.stand_in is an unsalted SHA-256 of the serial, published with as many decimal digits as the serial has characters. If a serial is a letter plus about ten digits (the reviewer's assumption, not checked), the whole input space hashes in minutes and the published digits leave few candidates. The wiki's serial-anonymization page makes this argument for the wallbox's short blocks, not for serials, and nothing records it as accepted. A keyed hash is out: both producers must agree and the repository is public. Found in the code review of 2026-12-27, T-127 (Code review round).

Options:
(a) Accept it and say so on the serial-anonymization page (a stand-in keeps a device recognisable across readings; it is not secrecy against someone who enumerates serials).
(b) Publish fewer digits, as wallbox.block_stand_ins does: every stand-in and file name changes, and T-249 (Stand-in drift) applies.
<!-- SECTION:DESCRIPTION:END -->
