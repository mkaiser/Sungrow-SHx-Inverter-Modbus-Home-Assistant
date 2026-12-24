---
id: T-259
title: Release before PyPI index
status: Ready
assignee: []
created_date: '2026-12-24T12:07:31Z'
labels:
  - release
  - agent
milestone: m-3
dependencies: []
priority: low
ordinal: 119000
workflow_history:
  - at: '2026-12-24T12:07:31Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Offer the GitHub release only once a client with a cached PyPI index can also see the new library version.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-24 13:07 CET. Korsberg on #786: Home Assistant logged at 12:31:01 CET 'no version of sungrow-modbus==1.0.5', although PyPI had it from 12:28:15 and the GitHub release came at 12:28:28 (release.yml run 51574384901). Likely a cached package index (cache lifetime to be checked, about 10 minutes assumed); the owner's page showed 1.0.5 afterwards, so it seems to have recovered by itself. Idea: a wait in release.yml between the pypi and the release job, as long as that cache lives.
<!-- SECTION:NOTES:END -->
