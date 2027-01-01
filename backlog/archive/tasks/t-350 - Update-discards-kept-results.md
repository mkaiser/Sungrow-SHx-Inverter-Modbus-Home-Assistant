---
id: T-350
title: Update discards kept results
status: Done
assignee: []
created_date: '2026-12-30T16:43:41Z'
updated_date: '2026-12-30T18:09:36Z'
field_updated_at:
  status: '2026-12-30T16:57:42.593Z'
  content: '2026-12-30T18:09:36.403Z'
labels:
  - diagnosis
  - agent
milestone: m-0
dependencies: []
priority: medium
ordinal: 201000
workflow_history:
  - at: '2026-12-30T16:43:42Z'
    status: WIP
  - at: '2026-12-30T16:57:42Z'
    from: WIP
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Discard every kept diagnosis result when the integration is updated, as the maintainer asked (2026-12-30): capability-test runs, the readings' checks and the interactive diagnosis's runs, for every device. Until now they started again only on new firmware or a new diagnosis schema. kept_firmware.py keeps them under LIBRARY_VERSION too, which the manifest pins to the integration's version; a store without it is from an earlier release.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-30 17:54 CET: kept_firmware.to_keep stores LIBRARY_VERSION, kept_under drops another version's; tests, doc/capability_tests.md, doc/dashboard_diagnosis.md, doc/architecture.md, wiki capability-test updated. Gate re-running; commit after green.

2026-12-30 19:09 CET: narrowed at the maintainer's word: only a minor release starts kept results again, a patch keeps them (KEPT_RELEASE = minor_of(LIBRARY_VERSION); a store without the key counts as 1.0's). The release skill's step 2 says a release that changes what the diagnosis asks or judges is a minor one.
<!-- SECTION:NOTES:END -->
