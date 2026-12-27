---
id: T-322
title: Runtime data exceptions
status: Done
assignee: []
created_date: '2026-12-28T08:06:28Z'
updated_date: '2026-12-28T08:07:42Z'
field_updated_at:
  status: '2026-12-28T08:07:42.823Z'
  content: '2026-12-28T08:07:42.823Z'
labels:
  - integration
  - agent
milestone: m-0
dependencies: []
priority: low
ordinal: 178000
workflow_history:
  - at: '2026-12-28T08:06:28Z'
    status: Ready
  - at: '2026-12-28T08:07:42Z'
    from: Ready
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Classify every use of hass.data in the integration and make tests/test_quality_scale.py hold the runtime-data rule to that list.

The test decides the rule by the literal hass.data[DOMAIN] being absent. Eleven modules use hass.data under keys of their own (counted 2026-12-28: __init__.py, coordinator.py, dashboard.py, diagnosis.py, download.py, modes.py, site_diagnosis.py, subdevice_retry.py, wallbox_address.py, wallbox_manager.py, write_owner.py). Read so far: diagnosis.py (a document kept across a reload) and subdevice_retry.py (a count kept across a reload) cannot be runtime data, which is dropped at unload; site_diagnosis.py keeps a per-entry object that is dropped at unload, but a Site entry has no runtime_data by decision (doc/architecture.md), and 29 places tell a device entry from a Site by that absence, so moving it there is no small change. The other eight are unread.

Per module: what is kept, for how long (the integration, an entry, across a reload), and whether it belongs in runtime_data. Then the test lists the modules allowed, each with its reason, and fails on a new one. The maintainer agreed on 2026-12-28 to the test naming its exceptions; moving the Site's diagnosis was agreed on a description that missed the 29 places, and is theirs to confirm again.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-28 09:07 CET: done for the test: tests/test_quality_scale.py lists the eleven modules with their reasons (HASS_DATA_USERS) and fails on a new one; that test file passes, make quick green in the hook, no full gate (one test file changed). Not moved: the Site's diagnosis (a Site has no runtime data, and 29 places tell a device entry by that) and wallbox_manager's per-entry verdict, named in the list as the one that could be runtime data. Moving either is the maintainer's to ask for.
<!-- SECTION:NOTES:END -->
