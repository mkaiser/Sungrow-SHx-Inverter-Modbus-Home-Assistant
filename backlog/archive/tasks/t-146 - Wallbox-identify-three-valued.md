---
id: T-146
title: Wallbox identify three-valued
status: Done
assignee:
  - '@claude'
created_date: '2026-12-01T07:00:00Z'
updated_date: '2026-12-01T07:43:00Z'
labels:
  - wallbox
  - agent
milestone: m-0
dependencies: []
ordinal: 52000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Make wallbox_direct.async_identify tell a lost read from 'not a wallbox'.

Found by T-127 (Code review round), unit Diagnosis scripts. device-diagnosis/scripts/python/wallbox_direct.py:85 returns None on a timeout or lost link as on 'not a wallbox', so a TLS wallbox that timed out during a sweep is reported as an unreadable WiNet-S port (sungrow_diagnosis.py:496-501). Fix: a three-valued result (wiki: failed-read-is-not-refusal) and a separate 'no answer' line in the sweep; a test with the real timeout type. Only what the pinned wheel has (device-diagnosis/reference.md).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-01 08:43 CET: done. wallbox_direct.async_identify returns NoAnswer(host, error) on a lost read, None on a refusal or no name; the sweep says the link lost the question instead of listing an unreadable port. Test in test_capability_test_cli.py.
<!-- SECTION:NOTES:END -->
